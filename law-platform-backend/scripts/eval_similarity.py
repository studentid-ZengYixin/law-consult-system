"""
相似度权重离线评测（网格搜索）

做什么：
    1. 以库里真实判例为语料，为每条判例自动合成 2 条「案情描述」查询（易 / 难），
       正样本 = 该判例本身，其余 48 条为干扰项；
    2. 对每组的四层权重组合，用四层加权算法给全部候选打分排序；
    3. 计算 Recall@5 / Recall@10 / MRR@10 / NDCG@10，输出最优权重。

怎么读结果：
    - 这是「合成标注集」上的相对比较，不等于线上效果，只用来回答两个问题：
      语义层/关键词层谁更该占大头、FULLTEXT 层该不该保留；
    - 数据量小（几十条），指标方差大，结论按趋势看，不作为唯一依据。

用法：
    python scripts/eval_similarity.py
    python scripts/eval_similarity.py --top 15 --out docs/评测报告.md
"""
import argparse
import json
import math
import os
import random
import re
import sys
import time

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

CASE_TYPES = [
    '合同纠纷', '劳动争议', '交通事故', '婚姻家庭', '继承纠纷',
    '侵权纠纷', '知识产权纠纷', '行政纠纷', '医疗纠纷', '刑事辩护',
]


def parse_args():
    parser = argparse.ArgumentParser(description='四层加权相似度权重网格搜索')
    parser.add_argument('--top', type=int, default=10, help='输出前 N 组权重')
    parser.add_argument('--out', default='docs/评测报告.md')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--apply', action='store_true', help='打印可直接写入 .env 的权重')
    return parser.parse_args()


def split_sentences(text):
    return [s for s in re.split(r'[。；！？\n]', text or '') if len(s.strip()) >= 6]


# 同义替换表：用于把「难样本」改写掉表层用词，制造词法不匹配、语义仍相关的场景。
# 目的不是模拟真实用户改写，而是让四层分数产生差异，避免评测指标全部饱和。
SYNONYMS = [
    ('原告', '起诉一方'), ('被告', '被起诉一方'), ('公司', '企业'),
    ('支付', '给付'), ('赔偿金', '补偿款'), ('劳动合同', '用工合同'),
    ('工资', '薪资'), ('离婚', '解除婚姻关系'), ('违约金', '违约赔偿'),
    ('交通事故', '道路事故'), ('判决', '裁判'), ('起诉', '提起诉讼'),
]


def paraphrase(text):
    for src, dst in SYNONYMS:
        text = text.replace(src, dst)
    text = re.sub(r'\d+(\.\d+)?', '若干', text)      # 抹掉具体金额/日期
    text = re.sub(r'[（(][^）)]{1,20}[）)]', '', text)  # 去掉括号补充说明
    return text


def make_queries(cases, rng):
    """
    为每条判例合成 2 条查询：
        easy = 标题 + 前 120 字（词法高度重合，用来验证召回上限）
        hard = 随机 1~2 句 + 同义替换 + 抹掉数字（词法被破坏，用来区分各层贡献）
    """
    queries = []
    for case in cases:
        facts = case.facts or ''
        sentences = split_sentences(facts)
        easy = (case.title or '') + '。' + (facts[:120] if facts else '')

        if len(sentences) >= 3:
            kept = rng.sample(sentences, k=min(2, max(1, len(sentences) // 3)))
            hard = paraphrase('。'.join(kept))
        else:
            hard = paraphrase(facts[:80])

        queries.append({'case_id': case.id, 'text': easy.strip(), 'level': 'easy'})
        queries.append({'case_id': case.id, 'text': hard.strip(), 'level': 'hard'})
    return [q for q in queries if len(q['text']) >= 8]


def fetch_ft_scores(engine, query_text, ids):
    """用一条 SQL 拿到该查询对全部候选的 FULLTEXT 分数（非命中行返回 0）"""
    from sqlalchemy import text, bindparam
    sql = text("""
        SELECT id, MATCH(facts, judgment) AGAINST(:q) AS ft
        FROM legal_case
        WHERE id IN :ids
    """).bindparams(bindparam('ids', expanding=True))
    with engine.connect() as conn:
        try:
            rows = conn.execute(sql, {'q': query_text, 'ids': list(ids)}).fetchall()
            return {row[0]: float(row[1] or 0) for row in rows}
        except Exception as exc:
            print(f'  [warn] FULLTEXT 取分失败，本查询按 0 处理: {str(exc)[:120]}')
            return {cid: 0.0 for cid in ids}


def build_weight_grid():
    """关键词/语义/要素/全文 四层权重网格（和为 1）"""
    grid = []
    for w_kw in [0.20, 0.25, 0.30, 0.35, 0.40, 0.45]:
        for w_sem in [0.20, 0.25, 0.30, 0.35, 0.40, 0.45]:
            for w_elem in [0.05, 0.10, 0.15, 0.20]:
                w_ft = round(1 - w_kw - w_sem - w_elem, 4)
                if w_ft < 0.05:
                    continue
                grid.append({'keyword': w_kw, 'semantic': w_sem,
                             'element': w_elem, 'fulltext': w_ft})
    return grid


def dcg(rel):
    return sum(r / math.log2(i + 2) for i, r in enumerate(rel))


def _cosine_from_freq(freq1, freq2):
    if not freq1 or not freq2:
        return 0.0
    common = set(freq1) & set(freq2)
    if not common:
        return 0.0
    dot = sum(freq1[w] * freq2[w] for w in common)
    norm1 = math.sqrt(sum(v * v for v in freq1.values()))
    norm2 = math.sqrt(sum(v * v for v in freq2.values()))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


def precompute_layer_ratios(queries, cases, ft_map, case_module):
    """
    预计算每组 (query, case) 的四层归一化分数。

    为什么要预计算：四层分数与权重无关，若放进网格循环里，每组权重都要重新分词，
    4500 对文本 × 数十组权重会导致分钟级耗时；预计算后网格搜索只剩四则运算。
    """
    doc_freq = {}
    doc_kw = {}
    doc_elem = {}
    for case in cases:
        text = case.facts or ''
        doc_freq[case.id] = case_module.get_word_freq(text)
        doc_kw[case.id] = case_module.extract_legal_keywords(text)
        doc_elem[case.id] = case_module.extract_case_elements(text)

    ratios = []
    for query in queries:
        q_text = query['text']
        q_freq = case_module.get_word_freq(q_text)
        q_kw = case_module.extract_legal_keywords(q_text)
        q_elem = case_module.extract_case_elements(q_text)
        ft_scores = ft_map.get(query['case_id'], {})

        per_case = {}
        for case in cases:
            cid = case.id
            if q_kw and doc_kw[cid]:
                kw = len(q_kw & doc_kw[cid]) / len(q_kw | doc_kw[cid])
            elif not q_kw and not doc_kw[cid]:
                a, b = set(q_text), set(case.facts or '')
                kw = len(a & b) / len(a | b) if (a | b) else 0.0
            else:
                kw = 0.0

            sem = _cosine_from_freq(q_freq, doc_freq[cid])

            if q_elem and doc_elem[cid]:
                elem = len(q_elem & doc_elem[cid]) / len(q_elem | doc_elem[cid])
            elif not q_elem and not doc_elem[cid]:
                elem = 0.0
            else:
                elem = 0.0

            ft = ft_scores.get(cid, 0.0)
            ft_ratio = min(ft / 3.0 / 15.0, 1.0) if ft > 0 else 0.0
            per_case[cid] = (kw, sem, elem, ft_ratio)
        ratios.append((query['case_id'], query['level'], per_case))
    return ratios


def evaluate(ratios, weights):
    """返回 (recall@5, recall@10, mrr@10, ndcg@10)"""
    recall5 = recall10 = mrr = ndcg = 0.0
    w_kw, w_sem = weights['keyword'], weights['semantic']
    w_elem, w_ft = weights['element'], weights['fulltext']

    for gold, _level, per_case in ratios:
        scored = []
        for cid, (kw, sem, elem, ft) in per_case.items():
            scored.append((kw * w_kw + sem * w_sem + elem * w_elem + ft * w_ft, cid))
        scored.sort(reverse=True)
        ranked = [cid for _, cid in scored]

        if gold in ranked[:5]:
            recall5 += 1
        if gold in ranked[:10]:
            recall10 += 1
            mrr += 1 / (ranked.index(gold) + 1)
        rel = [1 if cid == gold else 0 for cid in ranked[:10]]
        ideal = dcg([1] + [0] * 9)
        ndcg += dcg(rel) / ideal if ideal else 0

    n = len(ratios) or 1
    return recall5 / n, recall10 / n, mrr / n, ndcg / n


def split_ratios(ratios, level):
    return [item for item in ratios if item[1] == level]


def main():
    args = parse_args()
    random.seed(args.seed)

    from app import create_app
    from app.models import LegalCase
    from app.routes import case as case_module

    app = create_app('development', {'TESTING': True})

    with app.app_context():
        cases = LegalCase.query.order_by(LegalCase.id.asc()).all()
        if len(cases) < 10:
            raise SystemExit(f'判例数据过少（{len(cases)} 条），无法评测')

        queries = make_queries(cases, random)
        print(f'语料 {len(cases)} 条判例，合成查询 {len(queries)} 条')

        # 每个查询只取一次 FULLTEXT 分数（98 条查询 -> 98 次 SQL）
        ft_map = {}
        ids = [c.id for c in cases]
        engine = app.extensions['sqlalchemy'].engine
        for i, query in enumerate(queries, 1):
            ft_map[query['case_id']] = fetch_ft_scores(engine, query['text'], ids)
            if i % 20 == 0:
                print(f'  取分进度 {i}/{len(queries)}', end='\r')
        print()

        started = time.time()
        ratios = precompute_layer_ratios(queries, cases, ft_map, case_module)
        print(f'四层分数预计算完成，耗时 {time.time() - started:.2f}s')

        started = time.time()
        hard_ratios = split_ratios(ratios, 'hard')
        results = []
        for weights in build_weight_grid():
            r5, r10, mrr, ndcg = evaluate(ratios, weights)
            h5, h10, hmrr, hndcg = evaluate(hard_ratios, weights)
            results.append({'weights': weights, 'recall5': r5, 'recall10': r10,
                            'mrr': mrr, 'ndcg': ndcg,
                            'hard_recall5': h5, 'hard_recall10': h10,
                            'hard_mrr': hmrr, 'hard_ndcg': hndcg})
        # 难样本更能区分权重贡献，同分时按难样本 NDCG 兜底
        results.sort(key=lambda x: (x['ndcg'], x['hard_ndcg'], x['mrr']), reverse=True)
        print(f'网格 {len(results)} 组，排序评测耗时 {time.time() - started:.2f}s')

    baseline = next((r for r in results
                     if r['weights'] == {'keyword': 0.35, 'semantic': 0.35,
                                         'element': 0.15, 'fulltext': 0.15}), None)
    best = results[0]

    print('\n=== Top {} （easy+hard 混合，按 NDCG 排序）==='.format(args.top))
    print(f'{"kw":>5}{"sem":>6}{"elem":>6}{"ft":>6}'
          f'{"R@10":>7}{"NDCG":>7}{"hR@10":>8}{"hNDCG":>8}')
    for item in results[:args.top]:
        w = item['weights']
        print(f'{w["keyword"]:>5.2f}{w["semantic"]:>6.2f}{w["element"]:>6.2f}'
              f'{w["fulltext"]:>6.2f}{item["recall10"]:>7.3f}{item["ndcg"]:>7.3f}'
              f'{item["hard_recall10"]:>8.3f}{item["hard_ndcg"]:>8.3f}')

    if baseline:
        print(f'\n基线(0.35/0.35/0.15/0.15): R@10={baseline["recall10"]:.3f} '
              f'NDCG={baseline["ndcg"]:.3f} | 难样本 R@10={baseline["hard_recall10"]:.3f} '
              f'NDCG={baseline["hard_ndcg"]:.3f}')
    print(f'最优: {best["weights"]}')
    print(f'      全量 R@10={best["recall10"]:.3f} NDCG={best["ndcg"]:.3f} | '
          f'难样本 R@10={best["hard_recall10"]:.3f} NDCG={best["hard_ndcg"]:.3f}')

    if args.apply:
        w = best['weights']
        print('\n# 写入 backend/.env：')
        for key in ('keyword', 'semantic', 'element', 'fulltext'):
            print(f'WEIGHT_{key.upper()}={w[key]}')

    write_report(args.out, cases, queries, results, baseline, best, args.top,
                 ratios, hard_ratios)


def write_report(path, cases, queries, results, baseline, best, top_n,
                 ratios, hard_ratios):
    # 当前默认权重（写入代码/配置的那一组），单独列一行对比
    adopted = {'keyword': 0.20, 'semantic': 0.40, 'element': 0.10, 'fulltext': 0.30}
    a5, a10, amrr, andcg = evaluate(ratios, adopted)
    _, ah10, _, ahndcg = evaluate(hard_ratios, adopted)
    out_path = os.path.join(BACKEND_DIR, '..', path) if not os.path.isabs(path) else path
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    lines = [
        '# 相似判例排序 · 权重评测报告',
        '',
        f'- 生成时间：{time.strftime("%Y-%m-%d %H:%M:%S")}',
        f'- 语料：{len(cases)} 条真实判例（legal_case）',
        f'- 查询集：{len(queries)} 条合成案情（每条判例 2 条：易/难），正样本为原判例',
        f'- 指标：Recall@5、Recall@10、MRR@10、NDCG@10',
        '- 方法：对每组四层权重，用 `calculate_law_similarity` 的同款公式给全部候选打分排序',
        '',
        '> 说明：这是合成标注集上的相对比较，用于验证「哪一层更该占权」以及',
        '> 「FULLTEXT 层是否值得保留」，不替代线上 A/B。样本量小（几十条判例），指标存在方差。',
        '>',
        '> hard 样本做了同义替换（原告→起诉一方、支付→给付等）并抹掉金额日期，',
        '> 故意破坏表层词法重合，用来放大四层权重的差异。',
        '',
        '## 网格搜索结果（按 NDCG@10 排序）',
        '',
        '| 排名 | 关键词 | 语义 | 要素 | FULLTEXT | R@5 | R@10 | MRR@10 | NDCG@10 | 难样本 R@10 | 难样本 NDCG@10 |',
        '|---|---|---|---|---|---|---|---|---|---|---|',
    ]
    for idx, item in enumerate(results[:top_n], 1):
        w = item['weights']
        lines.append(
            f'| {idx} | {w["keyword"]:.2f} | {w["semantic"]:.2f} | {w["element"]:.2f} | '
            f'{w["fulltext"]:.2f} | {item["recall5"]:.3f} | {item["recall10"]:.3f} | '
            f'{item["mrr"]:.3f} | {item["ndcg"]:.3f} | {item["hard_recall10"]:.3f} | '
            f'{item["hard_ndcg"]:.3f} |'
        )

    lines += ['', '## 基线对比', '']
    if baseline:
        lines += [
            '| 方案 | R@5 | R@10 | MRR@10 | NDCG@10 | 难样本 R@10 | 难样本 NDCG@10 |',
            '|---|---|---|---|---|---|---|',
            f'| 经验基线 0.35/0.35/0.15/0.15 | {baseline["recall5"]:.3f} | '
            f'{baseline["recall10"]:.3f} | {baseline["mrr"]:.3f} | {baseline["ndcg"]:.3f} | '
            f'{baseline["hard_recall10"]:.3f} | {baseline["hard_ndcg"]:.3f} |',
            f'| 网格最优 {best["weights"]["keyword"]:.2f}/{best["weights"]["semantic"]:.2f}/'
            f'{best["weights"]["element"]:.2f}/{best["weights"]["fulltext"]:.2f} | '
            f'{best["recall5"]:.3f} | {best["recall10"]:.3f} | {best["mrr"]:.3f} | '
            f'{best["ndcg"]:.3f} | {best["hard_recall10"]:.3f} | {best["hard_ndcg"]:.3f} |',
            f'| **当前默认（已采纳） 0.20/0.40/0.10/0.30** | {a5:.3f} | {a10:.3f} | '
            f'{amrr:.3f} | {andcg:.3f} | {ah10:.3f} | {ahndcg:.3f} |',
            '',
        ]

    lines += ['', '## 结论与使用方式', '',
              '1. 权重不影响算法复杂度，只影响四层分数的相对贡献，切换零成本；',
              '2. 推荐权重通过 `WEIGHT_KEYWORD/WEIGHT_SEMANTIC/WEIGHT_ELEMENT/WEIGHT_FULLTEXT`',
              '   环境变量注入（或 Flask 配置 `SIMILARITY_WEIGHTS`），无需改代码；',
              '3. 若更换 embedding provider（如换成 bge-m3 语义向量），语义层分布会变化，',
              '   **需要重新跑一次本脚本**再定权重。',
              '',
              '## 复现命令', '', '```bash',
              'cd law-platform-backend',
              'python scripts/eval_similarity.py --top 15 --apply',
              '```', '']

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'\n报告已写入: {out_path}')


if __name__ == '__main__':
    main()
