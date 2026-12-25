"""
RAG 结果融合、精排与上下文拼装

为什么需要这一层：
    旧实现把语义结果和全文结果直接拼接、按 similarity 排序，有两个问题：
        1. 两路分数不同源：语义是余弦（local provider 实测 0.19~0.60），
           全文是饱和函数映射到 0.5~0.9，直接比较会让全文条目系统性压过语义条目；
        2. 去重时保留先出现的那条，同一条文档若先被语义召回，
           就会沿用语义低分，丢掉全文路给出的高分。

现在的做法：
    1. RRF（倒数排名融合）：只用排名、不用原始分数，天然规避量纲问题；
    2. 规则特征精排：对 RRF 后的候选做多特征线性加权
       （RRF 分 / query 覆盖率 / 标题命中 / 长度惩罚）；
    3. 上下文拼装：把最终候选格式化为带来源标注的 prompt 片段。

边界说明（不要包装）：
    这里的「精排」是规则特征加权，不等价于 cross-encoder rerank。
    真正的重排模型（如 bge-reranker）需要 query 与 doc 联合编码，本地跑不动。
    这一点在文档和口述里都要如实说明。
"""
import os

from app.services.embedding_service import normalize_text

DEFAULT_RRF_K = 60

# 规则精排权重：RRF 主导，词法类特征（覆盖率/标题）只做微调
#
# 权重调整记录（换 bge-m3 后重测，同一批查询只换权重）：
#   A 0.55/0.25/0.15/0.05 → 合成 MRR 0.988、真人问法 MRR 0.762
#   B 0.85/0.05/0.05/0.05 → 合成 MRR 0.978、真人问法 MRR 0.827
#   C 1.00/0/0/0（纯 RRF）→ 合成 MRR 0.975、真人问法 MRR 0.852
# 规律：词法特征权重越高，合成集（与文档同源的查询）越好看，真人问法越差，
# 属于典型的「在有偏合成集上调参」过拟合。线上以真人问法为准，故选 B。
DEFAULT_RERANK_WEIGHTS = {
    'rrf': 0.85,
    'coverage': 0.05,
    'title': 0.05,
    'length': 0.05,
}


def _cfg_int(name, default):
    try:
        from flask import current_app, has_app_context
        if has_app_context() and current_app.config.get(name) is not None:
            return int(current_app.config[name])
    except Exception:
        pass
    return int(os.getenv(name, default))


def get_rerank_weights():
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            weights = current_app.config.get('RAG_RERANK_WEIGHTS')
            if weights:
                return weights
    except Exception:
        pass
    return DEFAULT_RERANK_WEIGHTS


def _pick_representative(a, b):
    """
    同一文档被两路召回时选一个代表：
        优先 chunk 级结果（带 chunk_index，定位更精确），
        否则保留内容更长的那条。
    两路 similarity 不同源，不能直接比大小。
    """
    a_is_chunk = a.get('chunk_index') is not None
    b_is_chunk = b.get('chunk_index') is not None
    if a_is_chunk != b_is_chunk:
        return a if a_is_chunk else b
    return a if len(a.get('content') or '') >= len(b.get('content') or '') else b


def rrf_fuse(semantic_results, keyword_results, k=None):
    """
    RRF（Reciprocal Rank Fusion）

        score(doc) = Σ 1 / (k + rank_i)

    只看排名，不看原始分数，因此不要求两路分数同源可比。
    同一文档被两路同时召回时分数累加，自然被推到前面。

    :return: 按 RRF 分数倒序的候选列表，每项附带 rrf_score
    """
    k = DEFAULT_RRF_K if k is None else int(k)
    scores = {}
    representatives = {}

    for results in (semantic_results or [], keyword_results or []):
        for rank, item in enumerate(results, 1):
            key = f"{item['type']}_{item['id']}"
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            current = representatives.get(key)
            if current is None:
                representatives[key] = item
            else:
                representatives[key] = _pick_representative(current, item)

    ordered_keys = sorted(scores, key=scores.get, reverse=True)
    return [dict(representatives[key], rrf_score=round(scores[key], 6)) for key in ordered_keys]


def _char_ngrams(text, sizes=(2, 3)):
    """字符 2~3 gram 集合，用于计算 query 覆盖率"""
    text = normalize_text(text)
    grams = set()
    for size in sizes:
        if len(text) < size:
            continue
        for i in range(len(text) - size + 1):
            grams.add(text[i:i + size])
    return grams


def rerank(query, candidates, top_n=5, weights=None):
    """
    规则特征精排

    特征：
        rrf        RRF 分数归一化（主导项）
        coverage   query 的字符 n-gram 在候选文本中的覆盖率
        title      query 的字符 n-gram 在标题中的覆盖率（标题通常是案由的高度概括）
        length     长度因子，块越长信息越稀，超过 400 字轻微惩罚

    :return: 精排后的 top_n 候选，附带 rerank_score / coverage / title_hit
    """
    if not candidates:
        return []

    w = weights or get_rerank_weights()
    query_grams = _char_ngrams(query)
    max_rrf = max((item.get('rrf_score') or 0.0) for item in candidates) or 1.0

    scored = []
    for item in candidates:
        content = item.get('content') or ''
        title = item.get('title') or ''

        doc_grams = _char_ngrams(title + content)
        coverage = (len(query_grams & doc_grams) / len(query_grams)) if query_grams else 0.0

        title_grams = _char_ngrams(title)
        title_hit = (len(query_grams & title_grams) / len(query_grams)) if query_grams else 0.0

        content_len = len(content)
        length_factor = 1.0 if content_len <= 400 else max(0.0, 1 - (content_len - 400) / 2000)

        rrf_norm = (item.get('rrf_score') or 0.0) / max_rrf
        score = (w['rrf'] * rrf_norm
                 + w['coverage'] * coverage
                 + w['title'] * title_hit
                 + w['length'] * length_factor)

        scored.append(dict(
            item,
            rerank_score=round(score, 6),
            coverage=round(coverage, 4),
            title_hit=round(title_hit, 4),
        ))

    scored.sort(key=lambda x: x['rerank_score'], reverse=True)
    return scored[:top_n]


def build_context(results):
    """把最终候选拼装为带来源标注的参考资料文本（供 system prompt 引用）"""
    if not results:
        return ''

    parts = []
    for idx, item in enumerate(results, 1):
        if item['type'] == '判例':
            parts.append(
                f"参考资料{idx}【判例】\n"
                f"案号：{item.get('case_number', '')}\n"
                f"标题：{item['title']}\n"
                f"类型：{item.get('case_type', '')}\n"
                f"内容片段：{item.get('content', '')}"
            )
        else:
            parts.append(
                f"参考资料{idx}【法律知识】\n"
                f"标题：{item['title']}\n"
                f"分类：{item.get('category', '')}\n"
                f"内容片段：{item.get('content', '')}"
            )
    return '\n\n'.join(parts)
