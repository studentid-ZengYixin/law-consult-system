"""
向量化与语义召回服务

背景（为什么要重写）：
    旧实现 build_rag_context -> semantic_search 会对 legal_case / legal_knowledge 全表
    逐条调用一次 embeddings 接口：N 条数据就是 N 次 HTTP 调用，单次请求可能几十秒；
    而配置的 deepseek-embed 并不是 DeepSeek 官方开放的接口，请求失败后被 except 静默
    吞掉，语义召回实际长期为空，RAG 只靠关键词兜底，且日志里看不出来。

新实现：
    1. Provider 抽象：local（字符 n-gram 哈希向量，零依赖、确定性、可离线）
       与 openai（任意 OpenAI 兼容 /embeddings 接口）；
    2. 文档向量离线预计算并落库（doc_embedding），按 text_hash 增量更新；
    3. 查询时只算 1 次 query 向量，与内存矩阵做余弦，进程内矩阵缓存 + TTL；
    4. 失败不再静默：抛 EmbeddingError，由调用方降级到全文检索并输出 warning。

注意：local provider 输出的是「字符 n-gram 哈希 TF 向量」，属于词法级相似度，
不是神经语义向量；它的价值是零成本、可复现、离线可用。真实语义召回请配置
EMBEDDING_PROVIDER=openai + EMBEDDING_BASE_URL/EMBEDDING_API_KEY（如 bge-m3）。
"""
import hashlib
import logging
import math
import os
import re
import sys
import threading
import time
from array import array

from app import db

logger = logging.getLogger(__name__)

try:  # numpy 为可选加速项，缺失时退化为纯 Python 实现
    import numpy as _np
except Exception:  # pragma: no cover - 环境相关
    _np = None

SUPPORTED_NGRAM_RANGE = (1, 2, 3)
DEFAULT_LOCAL_DIM = 256
DEFAULT_LOCAL_THRESHOLD = 0.12
DEFAULT_REMOTE_THRESHOLD = 0.5
MATRIX_CACHE_TTL = 300
PURE_PYTHON_MAX_DOCS = 20000

# 分块参数：低于 min_len 的文档整篇一块，避免把短文本切碎破坏语义
DEFAULT_CHUNK_MIN_LEN = 400
DEFAULT_CHUNK_SIZE = 300
DEFAULT_CHUNK_OVERLAP = 50
_SENTENCE_SPLIT = re.compile(r'(?<=[。；！？!?;])')


class EmbeddingError(Exception):
    """向量化不可用（配置缺失、网络失败、维度不一致等）"""


def _cfg(name, default=None):
    """优先读 Flask 配置，其次读环境变量，最后返回默认值"""
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            value = current_app.config.get(name)
            if value is not None:
                return value
    except Exception:  # pragma: no cover - 非 Flask 上下文
        pass
    return os.getenv(name, default)


def normalize_text(text):
    """统一文本：小写、保留中英文与数字、压缩空白"""
    if not text:
        return ''
    return ''.join(ch for ch in str(text).lower() if ch.isalnum() or '\u4e00' <= ch <= '\u9fff')


def _l2_normalize(vec):
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


def split_into_chunks(text, min_len=None, size=None, overlap=None):
    """
    自适应分块

    策略（按顺序）：
        1. 空文本返回空列表；
        2. 长度不超过 min_len 的文档整篇作为 1 块
           —— 法律判例的事实描述通常只有百字，切分会直接破坏语义完整性，
              这里不做「为了切而切」；
        3. 否则先按段落切，仍超过 size 的段落再按句末标点切；
        4. 相邻块之间保留 overlap 字符，缓解跨块语义割裂。

    :return: [chunk_text, ...]
    """
    text = (text or '').strip()
    if not text:
        return []

    min_len = DEFAULT_CHUNK_MIN_LEN if min_len is None else int(min_len)
    size = DEFAULT_CHUNK_SIZE if size is None else int(size)
    overlap = DEFAULT_CHUNK_OVERLAP if overlap is None else int(overlap)

    if len(text) <= min_len:
        return [text]

    # 第一步：展开成不超过 size 的语义单元（段落优先，超长段落按句切）
    units = []
    for paragraph in re.split(r'\n\s*\n', text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= size:
            units.append(paragraph)
            continue
        buf = ''
        for sentence in _SENTENCE_SPLIT.split(paragraph):
            if not sentence.strip():
                continue
            if len(buf) + len(sentence) <= size:
                buf += sentence
            else:
                if buf:
                    units.append(buf)
                buf = sentence
        if buf:
            units.append(buf)

    # 第二步：贪心合并相邻单元，尽量接近 size，减少碎片块
    chunks = []
    buf = ''
    for unit in units:
        if not buf:
            buf = unit
        elif len(buf) + len(unit) <= size:
            buf += unit
        else:
            chunks.append(buf)
            buf = unit
    if buf:
        chunks.append(buf)

    # 第三步：补 overlap
    if overlap > 0 and len(chunks) > 1:
        merged = [chunks[0]]
        for i in range(1, len(chunks)):
            prev = chunks[i - 1]
            tail = prev[-overlap:] if len(prev) > overlap else prev
            merged.append(tail + chunks[i])
        chunks = merged

    return chunks


class LocalHashingProvider:
    """
    本地字符 n-gram 哈希向量（hashing trick）

    - 1~3 gram 覆盖中文单字、双字词与三字术语；
    - 有符号哈希（signed hashing）降低碰撞引入的偏差；
    - 词频做 1+log(tf) 次线性压缩，抑制长文本高频字主导；
    - 输出 L2 归一化，余弦相似度即点积。
    """

    def __init__(self, dim=DEFAULT_LOCAL_DIM, ngram_range=SUPPORTED_NGRAM_RANGE):
        self.dim = int(dim) if dim else DEFAULT_LOCAL_DIM
        self.ngram_range = ngram_range
        self.name = 'local-ngram'
        self.default_threshold = DEFAULT_LOCAL_THRESHOLD

    @property
    def model_key(self):
        return f'{self.name}-{self.dim}'

    def _tokens(self, text):
        text = normalize_text(text)
        tokens = []
        for n in self.ngram_range:
            if len(text) < n:
                continue
            for i in range(len(text) - n + 1):
                tokens.append(text[i:i + n])
        return tokens

    def embed_one(self, text):
        vec = [0.0] * self.dim
        counts = {}
        for token in self._tokens(text):
            counts[token] = counts.get(token, 0) + 1
        for token, count in counts.items():
            digest = hashlib.blake2b(token.encode('utf-8'), digest_size=8).digest()
            value = int.from_bytes(digest, 'little')
            idx = value % self.dim
            sign = 1.0 if (value >> 63) & 1 else -1.0
            vec[idx] += sign * (1.0 + math.log(count))
        return _l2_normalize(vec)

    def embed(self, texts):
        return [self.embed_one(t) for t in texts]


class OpenAICompatProvider:
    """OpenAI 兼容 /embeddings 接口（硅基流动 bge-m3、通义 text-embedding-v3 等）"""

    def __init__(self, base_url, api_key, model, dim=None, batch_size=16, timeout=20, retries=2):
        if not base_url or not api_key or not model:
            raise EmbeddingError(
                'EMBEDDING_PROVIDER=openai 需要同时配置 EMBEDDING_BASE_URL / '
                'EMBEDDING_API_KEY / EMBEDDING_MODEL'
            )
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model_name = model
        self.dim = int(dim) if dim else None
        self.batch_size = max(1, int(batch_size))
        self.timeout = timeout
        self.retries = retries
        self.name = 'openai'
        self.default_threshold = DEFAULT_REMOTE_THRESHOLD

    @property
    def model_key(self):
        return f'openai-{self.model_name}{"-" + str(self.dim) if self.dim else ""}'

    def _request(self, batch):
        import requests
        url = f'{self.base_url}/embeddings'
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}',
        }
        payload = {'model': self.model_name, 'input': batch}
        last_exc = None
        for attempt in range(self.retries + 1):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
                if resp.status_code >= 400:
                    raise EmbeddingError(
                        f'embedding 接口返回 {resp.status_code}: {resp.text[:200]}'
                    )
                data = resp.json().get('data', [])
                if len(data) != len(batch):
                    raise EmbeddingError(f'embedding 返回条数不匹配: {len(data)} != {len(batch)}')
                return [item['embedding'] for item in sorted(data, key=lambda x: x.get('index', 0))]
            except EmbeddingError:
                raise
            except Exception as exc:  # 网络类错误允许重试
                last_exc = exc
                if attempt < self.retries:
                    time.sleep(1.5 * (attempt + 1))
        raise EmbeddingError(f'embedding 请求失败: {last_exc}')

    def embed(self, texts):
        vectors = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]
            vectors.extend(self._request(batch))
        if not vectors:
            return vectors
        dims = {len(v) for v in vectors}
        if len(dims) != 1:
            raise EmbeddingError(f'embedding 维度不一致: {dims}')
        actual_dim = dims.pop()
        if self.dim and actual_dim != self.dim:
            raise EmbeddingError(
                f'embedding 维度 {actual_dim} 与配置 EMBEDDING_DIM={self.dim} 不一致'
            )
        self.dim = actual_dim
        return [_l2_normalize([float(x) for x in v]) for v in vectors]


_PROVIDER = None
_PROVIDER_LOCK = threading.Lock()
_MATRIX_CACHE = {}
_MATRIX_LOCK = threading.Lock()


def get_provider(force_refresh=False):
    """按配置构建并复用 provider 单例"""
    global _PROVIDER
    if _PROVIDER is not None and not force_refresh:
        return _PROVIDER
    with _PROVIDER_LOCK:
        if _PROVIDER is not None and not force_refresh:
            return _PROVIDER
        kind = str(_cfg('EMBEDDING_PROVIDER', 'local') or 'local').lower()
        dim = _cfg('EMBEDDING_DIM', DEFAULT_LOCAL_DIM)
        if kind == 'openai':
            provider = OpenAICompatProvider(
                base_url=_cfg('EMBEDDING_BASE_URL', ''),
                api_key=_cfg('EMBEDDING_API_KEY', ''),
                model=_cfg('EMBEDDING_MODEL', ''),
                dim=dim,
                batch_size=_cfg('EMBEDDING_BATCH_SIZE', 16),
                timeout=int(_cfg('EMBEDDING_TIMEOUT', 20)),
            )
        elif kind == 'local':
            provider = LocalHashingProvider(dim=dim)
        else:
            raise EmbeddingError(f'不支持的 EMBEDDING_PROVIDER: {kind}（可选 local / openai）')
        _PROVIDER = provider
        logger.info('embedding provider 就绪: %s', provider.model_key)
        return provider


def reset_provider():
    """测试与运行时热切换使用"""
    global _PROVIDER
    with _PROVIDER_LOCK:
        _PROVIDER = None
    clear_matrix_cache()


def resolve_threshold(explicit=None):
    """阈值优先级：显式入参 > 配置(>0) > provider 默认"""
    if explicit is not None and float(explicit) > 0:
        return float(explicit)
    configured = float(_cfg('RAG_SIMILARITY_THRESHOLD', 0) or 0)
    if configured > 0:
        return configured
    return get_provider().default_threshold


# ==================== 向量编解码 ====================

def pack_vector(vec):
    """float32 小端序打包，1024 维只占 4KB"""
    data = array('f', [float(x) for x in vec])
    if sys.byteorder == 'big':  # pragma: no cover - x86 环境不会进入
        data.byteswap()
    return data.tobytes()


def unpack_vector(blob):
    data = array('f')
    data.frombytes(blob)
    if sys.byteorder == 'big':  # pragma: no cover
        data.byteswap()
    return data.tolist()


def text_hash(text):
    return hashlib.sha1(normalize_text(text).encode('utf-8')).hexdigest()


# ==================== 缓存写入 ====================

_READY_ENGINES = set()


def _migrate_to_chunk_schema():
    """
    把 v1（文档级）表结构迁移到 v2（chunk 级），幂等。

    只在表已存在且缺列时执行 ALTER；全新库由 create(checkfirst=True) 直接建成新结构。
    """
    from sqlalchemy import inspect, text

    insp = inspect(db.engine)
    if 'doc_embedding' not in insp.get_table_names():
        return False

    columns = {col['name'] for col in insp.get_columns('doc_embedding')}
    dialect = db.engine.dialect.name
    changed = False
    if 'chunk_index' not in columns:
        int_type = 'INT' if dialect == 'mysql' else 'INTEGER'
        db.session.execute(text(
            f'ALTER TABLE doc_embedding ADD COLUMN chunk_index {int_type} NOT NULL DEFAULT 0'
        ))
        changed = True
    if 'chunk_text' not in columns:
        db.session.execute(text('ALTER TABLE doc_embedding ADD COLUMN chunk_text TEXT NULL'))
        changed = True
    if changed:
        db.session.commit()

    # 唯一键必须带上 chunk_index，否则同一文档的多个块会互相冲突。
    # 注意：SQLAlchemy 定义的 UniqueConstraint 在部分方言里不会出现在 get_indexes，
    # 所以这里同时合并 get_unique_constraints，避免误判后重复建键。
    existing_names = ({idx['name'] for idx in insp.get_indexes('doc_embedding')}
                      | {uk['name'] for uk in insp.get_unique_constraints('doc_embedding')})

    if 'uk_doc_model' in existing_names:
        if dialect == 'mysql':
            db.session.execute(text('ALTER TABLE doc_embedding DROP INDEX uk_doc_model'))
        else:
            db.session.execute(text('DROP INDEX IF EXISTS uk_doc_model'))
        db.session.commit()
        changed = True

    if 'uk_doc_chunk_model' not in existing_names:
        if dialect == 'mysql':
            db.session.execute(text(
                'ALTER TABLE doc_embedding '
                'ADD UNIQUE KEY uk_doc_chunk_model (doc_type, doc_id, chunk_index, model)'
            ))
        else:
            db.session.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS uk_doc_chunk_model '
                'ON doc_embedding (doc_type, doc_id, chunk_index, model)'
            ))
        db.session.commit()
        changed = True
    return changed


def ensure_table():
    """
    幂等建表 + 表结构迁移，避免已有库需要手工操作。

    注意：MySQL 在执行 DDL 后，同一连接上未提交的事务会报
    1412 Table definition has changed，因此这里先提交再建表。
    """
    from app.models.embedding import DocEmbedding

    engine_id = id(db.engine)
    if engine_id in _READY_ENGINES:
        return
    db.session.commit()
    DocEmbedding.__table__.create(bind=db.engine, checkfirst=True)
    db.session.commit()
    if _migrate_to_chunk_schema():
        logger.info('doc_embedding 已迁移到 chunk 级结构（新增 chunk_index/chunk_text）')
        clear_matrix_cache()
    _READY_ENGINES.add(engine_id)


def embed_documents(doc_type, items, force=False, batch_size=32, progress_cb=None):
    """
    批量预计算文档向量（chunk 级）

    :param doc_type: case / knowledge
    :param items: [(doc_id, text), ...] 文档级文本，内部自动分块
    :param force: 忽略 text_hash 强制重算
    :return: {'total': 文档数, 'chunks': 块数, 'embedded': 新增/更新块数, 'skipped': 跳过块数}
    """
    from app.models.embedding import DocEmbedding

    ensure_table()
    provider = get_provider()
    model = provider.model_key
    stats = {'total': 0, 'chunks': 0, 'embedded': 0, 'skipped': 0}

    # 展开为 chunk 级待处理项
    chunk_items = []
    for doc_id, text in items:
        stats['total'] += 1
        chunks = split_into_chunks(text)
        stats['chunks'] += len(chunks)
        for chunk_index, chunk_text in enumerate(chunks):
            chunk_items.append((doc_id, chunk_index, chunk_text))

    existing = {
        (row.doc_id, row.chunk_index): row
        for row in DocEmbedding.query.filter_by(doc_type=doc_type, model=model).all()
    }

    # 清理失效块（文档变短或重新分块后块数减少）
    valid_keys = {(doc_id, chunk_index) for doc_id, chunk_index, _ in chunk_items}
    stale_rows = [row for key, row in existing.items() if key not in valid_keys]
    for row in stale_rows:
        db.session.delete(row)
    if stale_rows:
        db.session.commit()

    pending = []
    for doc_id, chunk_index, chunk_text in chunk_items:
        digest = text_hash(chunk_text)
        row = existing.get((doc_id, chunk_index))
        if not force and row is not None and row.text_hash == digest:
            stats['skipped'] += 1
            continue
        pending.append((doc_id, chunk_index, chunk_text, digest))

    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        vectors = provider.embed([chunk_text for _, _, chunk_text, _ in batch])
        for (doc_id, chunk_index, chunk_text, digest), vector in zip(batch, vectors):
            row = existing.get((doc_id, chunk_index))
            if row is None:
                row = DocEmbedding(doc_type=doc_type, doc_id=doc_id, chunk_index=chunk_index, model=model)
                db.session.add(row)
            row.chunk_text = chunk_text
            row.dim = len(vector)
            row.text_hash = digest
            row.vector = pack_vector(vector)
        db.session.commit()
        stats['embedded'] += len(batch)
        if progress_cb:
            progress_cb(doc_type, stats['embedded'], len(pending))

    clear_matrix_cache()
    return stats


def load_cached(doc_type):
    """
    读取某类文档的全部块向量（带进程内矩阵缓存）

    :return: (keys, matrix, texts)
        keys   [(doc_id, chunk_index), ...]
        matrix numpy float32 矩阵（行已 L2 归一化）
        texts  与 keys 对齐的块原文
    """
    from app.models.embedding import DocEmbedding

    ensure_table()
    model = get_provider().model_key
    key = (doc_type, model)
    now = time.time()

    with _MATRIX_LOCK:
        cached = _MATRIX_CACHE.get(key)
        if cached and now - cached['ts'] < MATRIX_CACHE_TTL:
            return cached['keys'], cached['matrix'], cached['texts']

    rows = DocEmbedding.query.filter_by(doc_type=doc_type, model=model).all()
    keys = [(row.doc_id, row.chunk_index) for row in rows]
    texts = [row.chunk_text or '' for row in rows]
    dims = {row.dim for row in rows} or {0}

    if not rows:
        matrix = _empty_matrix(0)
    elif len(dims) > 1:
        raise EmbeddingError(f'{doc_type} 向量维度不一致: {dims}，请重建向量缓存')
    elif _np is not None:
        dim = dims.pop()
        matrix = _np.empty((len(rows), dim), dtype=_np.float32)
        for i, row in enumerate(rows):
            matrix[i] = _np.frombuffer(row.vector, dtype=_np.float32)
    else:
        matrix = [unpack_vector(row.vector) for row in rows]

    with _MATRIX_LOCK:
        _MATRIX_CACHE[key] = {'keys': keys, 'matrix': matrix, 'texts': texts, 'ts': now}
    return keys, matrix, texts


def _empty_matrix(dim):
    if _np is not None:
        return _np.empty((0, dim), dtype=_np.float32)
    return []


def clear_matrix_cache():
    with _MATRIX_LOCK:
        _MATRIX_CACHE.clear()


def matrix_size(doc_type):
    keys, _matrix, _texts = load_cached(doc_type)
    return len(keys)


# ==================== 相似度计算 ====================

def cosine_against_matrix(query_vec, matrix):
    """返回与矩阵每行的余弦相似度列表（矩阵行已归一化，故为点积）"""
    if _np is not None:
        if matrix.shape[0] == 0:
            return []
        query = _np.asarray(query_vec, dtype=_np.float32)
        return (matrix @ query).tolist()
    scores = []
    for row in matrix:
        scores.append(sum(a * b for a, b in zip(row, query_vec)))
    return scores


def semantic_query(query, doc_types=('case', 'knowledge'), top_n=4, threshold=None):
    """
    语义召回入口（chunk 级检索 + 文档级去重）

    同一文档的多个块可能同时命中，这里只保留最高分的块作为代表，
    避免单个文档挤占上下文、降低来源多样性。

    :return: [{'type': '判例'|'法律知识', 'id', 'chunk_index', 'title', 'content', 'similarity'}, ...]
    :raises EmbeddingError: provider 不可用或缓存为空
    """
    provider = get_provider()
    query_vec = provider.embed_one(query) if isinstance(provider, LocalHashingProvider) \
        else provider.embed([query])[0]
    min_score = resolve_threshold(threshold)

    best = {}
    for doc_type in doc_types:
        keys, matrix, texts = load_cached(doc_type)
        if not keys:
            continue
        if _np is None and len(keys) > PURE_PYTHON_MAX_DOCS:
            logger.warning('%s 向量数 %d 超过纯 Python 上限，仅检索前 %d 条',
                           doc_type, len(keys), PURE_PYTHON_MAX_DOCS)
            keys, matrix, texts = (keys[:PURE_PYTHON_MAX_DOCS],
                                   matrix[:PURE_PYTHON_MAX_DOCS],
                                   texts[:PURE_PYTHON_MAX_DOCS])
        scores = cosine_against_matrix(query_vec, matrix)
        for (doc_id, chunk_index), text, score in zip(keys, texts, scores):
            if score < min_score:
                continue
            dedup_key = (doc_type, doc_id)
            current = best.get(dedup_key)
            if current is None or score > current['score']:
                best[dedup_key] = {
                    'doc_type': doc_type,
                    'doc_id': doc_id,
                    'chunk_index': chunk_index,
                    'text': text,
                    'score': float(score),
                }

    if not best:
        return []

    ordered = sorted(best.values(), key=lambda item: item['score'], reverse=True)[:top_n]
    return _hydrate(ordered)


def _hydrate(candidates):
    """把 chunk 级候选补齐为可直接喂给 RAG 的结构（content 为命中块原文）"""
    from app.models.case import LegalCase, LegalKnowledge

    case_ids = [c['doc_id'] for c in candidates if c['doc_type'] == 'case']
    knowledge_ids = [c['doc_id'] for c in candidates if c['doc_type'] == 'knowledge']

    case_map = {c.id: c for c in LegalCase.query.filter(LegalCase.id.in_(case_ids)).all()} if case_ids else {}
    knowledge_map = {k.id: k for k in LegalKnowledge.query.filter(LegalKnowledge.id.in_(knowledge_ids)).all()} \
        if knowledge_ids else {}

    results = []
    for item in candidates:
        doc_type, doc_id, score = item['doc_type'], item['doc_id'], item['score']
        if doc_type == 'case' and doc_id in case_map:
            case = case_map[doc_id]
            results.append({
                'type': '判例',
                'id': case.id,
                'chunk_index': item['chunk_index'],
                'title': case.title,
                'case_number': case.case_number,
                'case_type': case.case_type,
                'content': item['text'],
                'similarity': round(score, 4),
            })
        elif doc_type == 'knowledge' and doc_id in knowledge_map:
            knowledge = knowledge_map[doc_id]
            results.append({
                'type': '法律知识',
                'id': knowledge.id,
                'chunk_index': item['chunk_index'],
                'title': knowledge.title,
                'category': knowledge.category,
                'content': item['text'],
                'similarity': round(score, 4),
            })
    return results
