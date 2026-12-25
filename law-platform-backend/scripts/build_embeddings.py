"""
离线构建文档向量缓存

用法（在 law-platform-backend 目录下执行）：
    # 本地零依赖哈希向量（默认，离线可用）
    python scripts/build_embeddings.py

    # 接入真实语义模型（OpenAI 兼容 /embeddings，如硅基流动 bge-m3）
    set EMBEDDING_PROVIDER=openai
    set EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
    set EMBEDDING_API_KEY=sk-xxx
    set EMBEDDING_MODEL=BAAI/bge-m3
    python scripts/build_embeddings.py --force

参数：
    --doc-types case,knowledge   只处理指定类型
    --force                      忽略 text_hash 全量重算
    --batch-size 32              单批 embedding 条数
    --limit N                    调试用，每类只取前 N 条
"""
import argparse
import os
import sys
import time

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)


def parse_args():
    parser = argparse.ArgumentParser(description='构建法律判例/知识库向量缓存')
    parser.add_argument('--doc-types', default='case,knowledge')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--text-field', default='auto',
                        help='auto: 判例用 facts，知识用 content')
    return parser.parse_args()


def collect_items(doc_type, limit=0):
    """
    取待向量化文本（文档级，分块在 embedding_service.split_into_chunks 内完成）

    说明：
        - 判例把标题 + 事实 + 判决结果一起作为源文本，判决结果里常含结论性表述，
          对「类似案情会怎么判」这类提问有直接价值；
        - 标题通常就是案由的高度概括，短查询更容易命中。
    """
    from app.models import LegalCase, LegalKnowledge

    if doc_type == 'case':
        query = LegalCase.query.order_by(LegalCase.id.asc())
        rows = query.limit(limit).all() if limit else query.all()
        return [
            (row.id, f'{row.title}\n{row.facts or ""}\n{row.judgment or ""}')
            for row in rows
        ]
    if doc_type == 'knowledge':
        query = LegalKnowledge.query.order_by(LegalKnowledge.id.asc())
        rows = query.limit(limit).all() if limit else query.all()
        return [(row.id, f'{row.title}\n{row.content or ""}') for row in rows]
    raise SystemExit(f'未知 doc_type: {doc_type}')


def main():
    args = parse_args()
    from app import create_app
    from app.services.embedding_service import (
        embed_documents, get_provider, EmbeddingError, matrix_size,
    )

    app = create_app('development')
    started = time.time()

    with app.app_context():
        try:
            provider = get_provider()
        except EmbeddingError as exc:
            raise SystemExit(f'向量化 provider 初始化失败: {exc}')

        print(f'provider = {provider.model_key}')
        if provider.model_key.startswith('local'):
            print('提示：local provider 为字符 n-gram 哈希向量（词法级），'
                  '如需神经语义向量请配置 EMBEDDING_PROVIDER=openai')

        total = {'total': 0, 'chunks': 0, 'embedded': 0, 'skipped': 0}
        for doc_type in [t.strip() for t in args.doc_types.split(',') if t.strip()]:
            items = collect_items(doc_type, args.limit)
            if not items:
                print(f'[{doc_type}] 无数据，跳过')
                continue
            print(f'[{doc_type}] 待处理 {len(items)} 篇文档 ...')
            stats = embed_documents(
                doc_type, items,
                force=args.force,
                batch_size=args.batch_size,
                progress_cb=lambda dt, done, all_: print(f'  {dt}: {done}/{all_}', end='\r'),
            )
            print()
            for key in total:
                total[key] += stats[key]
            print(f'[{doc_type}] 完成：文档 {stats["total"]} 篇 / 切块 {stats["chunks"]} 个，'
                  f'新增或更新 {stats["embedded"]}，跳过 {stats["skipped"]}，'
                  f'缓存总数 {matrix_size(doc_type)}')

    print(f'总耗时 {time.time() - started:.2f}s，'
          f'文档={total["total"]} 块={total["chunks"]} '
          f'embedded={total["embedded"]} skipped={total["skipped"]}')


if __name__ == '__main__':
    main()
