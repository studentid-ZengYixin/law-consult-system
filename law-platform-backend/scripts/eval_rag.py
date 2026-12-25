"""
RAG 链路召回评测（chunk 级 + 融合/精排消融）

做什么：
    1. 合成查询：沿用 eval_similarity 的 1 易 1 难构造，正样本 = 原判例；
    2. 真人问法：内置 20 条口语化提问（不抄原文），用来暴露合成查询虚高的问题；
    3. 消融对比：固定查询集，逐级打开「宽召回 / 去重策略 / RRF / 规则精排」，
       量化每一步的增益，最终对比改造前后的线上口径。

怎么读结果：
    - 合成查询集的绝对值偏高（查询与文档同源），只看相对差异，不看绝对值；
    - 真人问法集更接近线上，但样本只有 20 条，方差大；
    - 两套结果要分开看，不能混着报一个数。

前置条件：
    doc_embedding 已有 chunk 级向量缓存，否则先执行：
        python scripts/build_embeddings.py --force

用法（在 law-platform-backend 目录下执行）：
    python scripts/eval_rag.py
    python scripts/eval_rag.py --out docs/RAG召回评测.md
"""
import argparse
import os
import random
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, BACKEND_DIR)
# 复用 eval_similarity 的合成查询逻辑，保证与类案检索评测同一套口径
sys.path.insert(0, SCRIPT_DIR)

# 真人问法样本：(口语化提问, 期望命中的判例 id)
# 构造原则：不抄原文用词、带省略与指代，模拟真实用户第一句话
REALISTIC_QUERIES = [
    ('员工离职后把公司的客户名单带走了，能不能告他', 1),
    ('货已经全部交付了，对方一直拖着不给尾款怎么办', 2),
    ('朋友借钱到期不还，只有一张借条能起诉吗', 3),
    ('租客拖欠房租好几个月，房东能不能直接解约', 4),
    ('公司连续几个月不发工资，我们十几个人该怎么办', 5),
    ('公司说部门撤销就把我辞了，没提前通知也没给补偿', 6),
    ('在工地干活从架子上摔下来，公司没给交社保还能赔吗', 7),
    ('上班一年公司一直没签合同，离职能不能要双倍工资', 8),
    ('老婆出轨了，离婚房子和存款应该怎么分', 9),
    ('离婚孩子抚养权归谁，我收入比他高', 10),
    ('订婚给了彩礼后来没结成，钱还能要回来吗', 11),
    ('老人去世留下房子和存款，几个子女怎么分', 12),
    ('开车把人撞了责任怎么认定，要赔哪些钱', 13),
    ('出车祸了保险公司拒赔该怎么办', 15),
    ('偷东西价值多少钱会被判刑', 17),
    ('喝了一点酒开车算不算醉驾，会怎么判', 19),
    ('买的东西有质量问题把人弄伤了，应该找谁赔', 45),
    ('别人用了我们注册的商标卖货，怎么维权', 48),
    ('医院做手术出了事故，能不能要求赔偿', 56),
    ('物业费该不该交，物业服务根本不到位', 68),
]

# 融合策略（与内部实现的适配层）
def fuse_order(semantic_results, keyword_results, limit):
    """旧线上口径：拼接后按 similarity 倒序，去重保留先出现的那条"""
    seen = set()
    merged = []
    for item in list(semantic_results) + list(keyword_results):
        key = f"{item['type']}_{item['id']}"
        if key not in seen:
            seen.add(key)
            merged.append(item)
    merged.sort(key=lambda x: x.get('similarity', 0), reverse=True)
    return merged[:limit]


def fuse_max(semantic_results, keyword_results, limit):
    """去重时取两路中更高的 similarity"""
    best = {}
    for item in list(semantic_results) + list(keyword_results):
        key = f"{item['type']}_{item['id']}"
        if key not in best or item.get('similarity', 0) > best[key].get('similarity', 0):
            best[key] = item
    merged = sorted(best.values(), key=lambda x: x.get('similarity', 0), reverse=True)
    return merged[:limit]


def fuse_rrf(semantic_results, keyword_results, limit):
    """RRF 倒数排名融合（调用线上同一实现）"""
    from app.services.rag_service import rrf_fuse
    return rrf_fuse(semantic_results, keyword_results)[:limit]


# 消融规格：(策略名, 召回档位, 融合函数, 是否精排, 说明)
STRATEGY_SPECS = [
    ('v1_order', 'narrow', fuse_order, False, '旧线上：top4+top3，按分数混排'),
    ('v1_rrf', 'narrow', fuse_rrf, False, '旧召回 + RRF'),
    ('v2_order', 'wide', fuse_order, False, '宽召回 top20+20 + 旧融合'),
    ('v2_max', 'wide', fuse_max, False, '宽召回 + 去重取最高分'),
    ('v2_rrf', 'wide', fuse_rrf, False, '宽召回 + RRF'),
    ('v2_rrf_rerank', 'wide', fuse_rrf, True, '新线上：宽召回 + RRF + 规则精排'),
]

RECALL_PROFILES = {
    'narrow': (4, 3),
    'wide': (20, 20),
}


def parse_args():
    parser = argparse.ArgumentParser(description='RAG 链路召回评测（chunk 级 + 消融）')
    parser.add_argument('--out', default='../docs/RAG召回评测.md')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--max-context', type=int, default=7, help='最终上下文条数（与线上一致）')
    parser.add_argument('--rough-n', type=int, default=30, help='精排前的候选池大小')
    parser.add_argument('--main-strategy', default='v2_rrf_rerank', help='报告主结果使用的策略')
    return parser.parse_args()


def first_rank(results, gold_case_id):
    for idx, item in enumerate(results, 1):
        if item['type'] == '判例' and item['id'] == gold_case_id:
            return idx
    return None


def collect_recalls(queries, semantic_search, keyword_search, sem_top, kw_top, label):
    """按给定召回档位收集一次召回结果，供多种策略复用"""
    recalls = []
    for i, q in enumerate(queries, 1):
        recalls.append({
            'level': q['level'],
            'case_id': q['case_id'],
            'text': q['text'],
            'sem': semantic_search(q['text'], top_n=sem_top),
            'kw': keyword_search(q['text'], top_n=kw_top),
        })
        if i % 20 == 0:
            print(f'  {label} 召回进度 {i}/{len(queries)}', end='\r')
    print()
    return recalls


def build_rows(recalls, fuse_fn, use_rerank, max_context, rough_n):
    from app.services.rag_service import rerank

    rows = []
    for r in recalls:
        merged = fuse_fn(r['sem'], r['kw'], max(rough_n, max_context))
        if use_rerank:
            merged = rerank(r['text'], merged, top_n=max_context)
        else:
            merged = merged[:max_context]
        rows.append({
            'level': r['level'],
            'case_id': r['case_id'],
            'sem_rank': first_rank(r['sem'], r['case_id']),
            'kw_rank': first_rank(r['kw'], r['case_id']),
            'final_rank': first_rank(merged, r['case_id']),
            'final_size': len(merged),
            'sem_empty': len(r['sem']) == 0,
        })
    return rows


def summarize(rows, rank_key):
    """单正样本下 Hit@k 等价于 Recall@k"""
    n = len(rows)
    if n == 0:
        return {'n': 0, 'hit': 0, 'hit_rate': 0.0, 'mrr': 0.0, 'avg_rank': 0.0}
    hits = [r[rank_key] for r in rows if r[rank_key]]
    return {
        'n': n,
        'hit': len(hits),
        'hit_rate': len(hits) / n,
        'mrr': sum(1.0 / rank for rank in hits) / n,
        'avg_rank': (sum(hits) / len(hits)) if hits else 0.0,
    }


def subset(rows, level):
    return [r for r in rows if r['level'] == level]


def write_report(path, meta, table, single_route, main_rows, max_context):
    lines = []
    lines.append('# RAG 链路召回评测报告')
    lines.append('')
    lines.append(f"- 生成时间：{meta['ts']}")
    lines.append(f"- 语料：{meta['n_case']} 条判例 / {meta['n_knowledge']} 条法律知识")
    lines.append(f"- 向量缓存：{meta['n_vector']} 块（provider = `{meta['provider']}`）")
    lines.append(f"- 分块结果：判例 {meta['n_case']} 篇 → {meta['n_case_chunks']} 块；"
                 f"知识 {meta['n_knowledge']} 篇 → {meta['n_knowledge_chunks']} 块")
    lines.append(f"- 查询集：合成 {meta['n_synth']} 条（1 易 1 难）+ 真人问法 {meta['n_real']} 条")
    lines.append(f"- 最终上下文条数：{max_context}；阈值：{meta['threshold']}")
    lines.append('')
    lines.append('> 两套查询集必须分开看：')
    lines.append('> - **合成查询**的易样本取自判例标题 + 正文前 120 字，与入库文本同源，')
    lines.append('>   绝对值偏高，只用来看相对差异（哪一步有增益）；')
    lines.append('> - **真人问法**是 20 条口语化提问，不抄原文用词，更接近线上，但样本小、方差大。')
    lines.append('')
    lines.append('## 策略消融（同一批查询，逐级打开各环节）')
    lines.append('')
    lines.append('| 策略 | 说明 | 合成 Hit@k | 合成 MRR | 易样本 MRR | 难样本 MRR | 真人 Hit@k | 真人 MRR |')
    lines.append('|---|---|---|---|---|---|---|---|')
    for row in table:
        lines.append(
            f"| {row['name']} | {row['desc']} | {row['synth_hit']:.3f} | {row['synth_mrr']:.3f} | "
            f"{row['easy_mrr']:.3f} | {row['hard_mrr']:.3f} | "
            f"{row['real_hit']:.3f} | {row['real_mrr']:.3f} |"
        )
    lines.append('')
    lines.append('## 单路召回基线（宽召回档位，不经融合）')
    lines.append('')
    lines.append('| 召回路径 | 合成 Hit@k | 合成 MRR | 难样本 MRR | 真人 Hit@k | 真人 MRR |')
    lines.append('|---|---|---|---|---|---|')
    for row in single_route:
        lines.append(
            f"| {row['label']} | {row['synth_hit']:.3f} | {row['synth_mrr']:.3f} | "
            f"{row['hard_mrr']:.3f} | {row['real_hit']:.3f} | {row['real_mrr']:.3f} |"
        )
    lines.append('')
    lines.append('## 改造前后对比')
    lines.append('')
    v1 = next((r for r in table if r['name'] == 'v1_order'), None)
    v2 = next((r for r in table if r['name'] == meta['main_strategy']), None)
    if v1 and v2:
        lines.append('| 口径 | 合成 MRR | 难样本 MRR | 真人 MRR |')
        lines.append('|---|---|---|---|')
        lines.append(f"| 改造前（{v1['name']}） | {v1['synth_mrr']:.3f} | {v1['hard_mrr']:.3f} | {v1['real_mrr']:.3f} |")
        lines.append(f"| 改造后（{v2['name']}） | {v2['synth_mrr']:.3f} | {v2['hard_mrr']:.3f} | {v2['real_mrr']:.3f} |")
        lines.append('')
        lines.append('> 改造包含三件事：从文档级改 chunk 级检索、融合改为 RRF、加入规则特征精排。')
        lines.append('> 结论来自同一批查询，差异全部来自检索与排序链路，不是样本变化。')
    lines.append('')
    lines.append('## 链路健康度')
    lines.append('')
    lines.append(f"- 语义路返回空的查询占比：{meta['sem_empty_rate']:.1%}")
    lines.append(f"- 最终上下文为空的查询占比：{meta['final_empty_rate']:.1%}")
    lines.append(f"- 最终上下文平均条数：{meta['avg_context_size']:.2f} / {max_context}")
    lines.append('')
    lines.append('## 局限性（必须和指标一起读）')
    lines.append('')
    lines.append('1. 合成查询与文档同源：易样本直接取标题 + 正文前 120 字，验证的是召回上限；')
    lines.append('2. 真人问法只有 20 条：更接近线上，但样本小、方差大，不能外推成线上指标；')
    lines.append('3. 语料仅 49 条判例 + 70 条知识：候选池小，Hit@7 天然偏高；')
    lines.append('4. 单正样本：只认原判例，未标注其他相关判例，recall 定义偏严格；')
    lines.append('5. 精排是规则特征加权，不等价于 cross-encoder rerank；')
    lines.append('6. 只评「检索到没」，不评「生成是否忠实使用资料」，后者需要 faithfulness 类指标。')
    lines.append('')
    lines.append('## 复现命令')
    lines.append('')
    lines.append('```bash')
    lines.append('cd law-platform-backend')
    lines.append('python scripts/build_embeddings.py --force   # 构建 chunk 级向量缓存')
    display = path.replace(BACKEND_DIR + os.sep, '').replace(BACKEND_DIR + '/', '')
    lines.append(f'python scripts/eval_rag.py --out {display}')
    lines.append('```')
    lines.append('')

    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

    args = parse_args()
    random.seed(args.seed)

    from eval_similarity import make_queries

    from app import create_app
    from app.models import LegalCase, LegalKnowledge
    from app.models.embedding import DocEmbedding
    from app.routes.ai_chat import semantic_search, keyword_search
    from app.services.embedding_service import get_provider, resolve_threshold

    app = create_app('development', {'TESTING': True})

    with app.app_context():
        cases = LegalCase.query.order_by(LegalCase.id.asc()).all()
        if len(cases) < 10:
            raise SystemExit(f'判例数据过少（{len(cases)} 条），无法评测')

        provider = get_provider()
        try:
            n_vector = DocEmbedding.query.filter_by(model=provider.model_key).count()
            n_case_chunks = DocEmbedding.query.filter_by(doc_type='case', model=provider.model_key).count()
            n_knowledge_chunks = DocEmbedding.query.filter_by(doc_type='knowledge', model=provider.model_key).count()
        except Exception as exc:
            raise SystemExit(f'doc_embedding 表不可用（{exc}），请先执行 build_embeddings.py')

        if n_vector == 0:
            raise SystemExit('doc_embedding 无向量缓存，请先执行：python scripts/build_embeddings.py --force')

        n_knowledge = LegalKnowledge.query.count()

        synthetic = make_queries(cases, random)
        realistic = [{'case_id': cid, 'text': text, 'level': 'realistic'}
                     for text, cid in REALISTIC_QUERIES]
        all_queries = synthetic + realistic

        print(f'语料 {len(cases)} 判例 / {n_knowledge} 知识，向量缓存 {n_vector} 块（{provider.model_key}）')
        print(f'判例 {n_case_chunks} 块 / 知识 {n_knowledge_chunks} 块；'
              f'查询 合成 {len(synthetic)} + 真人 {len(realistic)}')

        recall_cache = {}
        for profile, (sem_top, kw_top) in RECALL_PROFILES.items():
            print(f'收集召回档位 {profile}（语义 top{sem_top} / 关键词 top{kw_top}）...')
            recall_cache[profile] = collect_recalls(
                all_queries, semantic_search, keyword_search, sem_top, kw_top, profile)

        table = []
        rows_by_strategy = {}
        for name, profile, fuse_fn, use_rerank, desc in STRATEGY_SPECS:
            rows = build_rows(recall_cache[profile], fuse_fn, use_rerank,
                              args.max_context, args.rough_n)
            rows_by_strategy[name] = rows
            synth_rows = [r for r in rows if r['level'] in ('easy', 'hard')]
            real_rows = subset(rows, 'realistic')
            synth = summarize(synth_rows, 'final_rank')
            table.append({
                'name': name,
                'desc': desc,
                'synth_hit': synth['hit_rate'],
                'synth_mrr': synth['mrr'],
                'easy_mrr': summarize(subset(rows, 'easy'), 'final_rank')['mrr'],
                'hard_mrr': summarize(subset(rows, 'hard'), 'final_rank')['mrr'],
                'real_hit': summarize(real_rows, 'final_rank')['hit_rate'],
                'real_mrr': summarize(real_rows, 'final_rank')['mrr'],
            })

        # 单路基线（宽召回）：直接从原始召回结果算正样本位次
        wide = recall_cache['wide']
        wide_ranked = [{
            'level': r['level'],
            'sem_rank': first_rank(r['sem'], r['case_id']),
            'kw_rank': first_rank(r['kw'], r['case_id']),
        } for r in wide]
        synth_wide = [r for r in wide_ranked if r['level'] in ('easy', 'hard')]
        real_wide = [r for r in wide_ranked if r['level'] == 'realistic']
        hard_wide = [r for r in wide_ranked if r['level'] == 'hard']
        single_route = []
        for label, key in (('语义路', 'sem_rank'), ('关键词路', 'kw_rank')):
            single_route.append({
                'label': label,
                'synth_hit': summarize(synth_wide, key)['hit_rate'],
                'synth_mrr': summarize(synth_wide, key)['mrr'],
                'hard_mrr': summarize(hard_wide, key)['mrr'],
                'real_hit': summarize(real_wide, key)['hit_rate'],
                'real_mrr': summarize(real_wide, key)['mrr'],
            })

        main_rows = rows_by_strategy[args.main_strategy]
        meta = {
            'ts': time.strftime('%Y-%m-%d %H:%M:%S'),
            'n_case': len(cases),
            'n_knowledge': n_knowledge,
            'n_vector': n_vector,
            'n_case_chunks': n_case_chunks,
            'n_knowledge_chunks': n_knowledge_chunks,
            'provider': provider.model_key,
            'n_synth': len(synthetic),
            'n_real': len(realistic),
            'threshold': resolve_threshold(),
            'main_strategy': args.main_strategy,
            'sem_empty_rate': sum(1 for r in main_rows if r['sem_empty']) / len(main_rows),
            'final_empty_rate': sum(1 for r in main_rows if r['final_size'] == 0) / len(main_rows),
            'avg_context_size': sum(r['final_size'] for r in main_rows) / len(main_rows),
        }

    print('\n=== 策略消融 ===')
    print(f'{"策略":<16}{"合成Hit":>9}{"合成MRR":>9}{"易MRR":>8}{"难MRR":>8}{"真人Hit":>9}{"真人MRR":>9}')
    for row in table:
        print(f'{row["name"]:<16}{row["synth_hit"]:>9.3f}{row["synth_mrr"]:>9.3f}'
              f'{row["easy_mrr"]:>8.3f}{row["hard_mrr"]:>8.3f}'
              f'{row["real_hit"]:>9.3f}{row["real_mrr"]:>9.3f}')

    print('\n=== 单路基线（宽召回）===')
    for row in single_route:
        print(f'{row["label"]:<8} 合成Hit={row["synth_hit"]:.3f} 合成MRR={row["synth_mrr"]:.3f} '
              f'难MRR={row["hard_mrr"]:.3f} 真人Hit={row["real_hit"]:.3f} 真人MRR={row["real_mrr"]:.3f}')

    out_path = args.out
    if not os.path.isabs(out_path):
        out_path = os.path.join(BACKEND_DIR, out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    write_report(out_path, meta, table, single_route, main_rows, args.max_context)
    print(f'\n报告已写入：{out_path}')


if __name__ == '__main__':
    main()
