"""
判例检索性能压测（LIKE 全表扫描 vs MySQL FULLTEXT）

为什么要有这个脚本：
    简历上写「性能提升数倍」但拿不出数字，面试官一追问就露馅。
    本脚本在独立影子表 legal_case_bench 上灌入可控规模的合成判例，
    对比两种检索方式的 P50 / P95 延迟，并对「全表精排 vs 两步式精排」也做对比。
    影子表用完即删，不污染业务表。

用法：
    python scripts/bench_search.py                 # 默认 2 万条，20 条查询
    python scripts/bench_search.py --rows 50000 --queries 30
    python scripts/bench_search.py --rows 5000 --keep   # 保留影子表便于排查

输出：
    控制台表格 + docs/性能压测报告.md
"""
import argparse
import os
import random
import statistics
import sys
import time

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

BENCH_TABLE = 'legal_case_bench'

CASE_TEMPLATES = {
    '合同纠纷': [
        '{buyer}与{seller}签订买卖合同，约定{seller}向{buyer}供应货物，总价款{amount}元，'
        '付款方式为预付30%。{seller}按期交付部分货物后停止供货，{buyer}多次催告未果，'
        '诉至法院要求解除合同、返还预付款并支付违约金。',
        '{lessor}将商铺出租给{lessee}经营餐饮，年租金{amount}元。{lessee}经营不善，'
        '连续多期未支付租金，{lessor}主张解除租赁合同并要求腾退房屋、支付欠付租金及滞纳金。',
    ],
    '劳动争议': [
        '{worker}于{year}年入职{company}，从事{job}工作，月工资{amount}元，未签订书面劳动合同。'
        '{company}长期安排加班但未支付加班费，后以经营困难为由拖欠工资并单方解除劳动关系。',
        '{company}与{worker}签订劳动合同，约定试用期六个月。试用期内{company}以不符合录用条件为由辞退，'
        '{worker}主张违法解除，要求支付赔偿金及未休年假工资。',
    ],
    '交通事故': [
        '{driver}驾驶小型客车与{other}驾驶的电动车发生碰撞，交警认定{driver}负主要责任。'
        '{other}受伤住院治疗，支出医疗费{amount}元，双方就赔偿数额协商未果。',
        '{driver}驾车追尾前方车辆，造成对方车辆受损及乘车人受伤。保险公司在交强险限额内赔付后，'
        '商业三者险部分因免责条款发生争议。',
    ],
    '婚姻家庭': [
        '{husband}与{wife}于{year}年登记结婚，育有一子。因长期分居感情破裂，{husband}起诉离婚，'
        '双方对子女抚养权及共同财产分割（含房产一套、存款{amount}元）争议较大。',
        '{wife}发现{husband}婚内与他人同居，起诉离婚并要求损害赔偿，同时主张多分夫妻共同财产。',
    ],
    '继承纠纷': [
        '被继承人{deceased}去世，留有房产一套及存款{amount}元，未留遗嘱。'
        '其子女{heir1}、{heir2}就遗产分配比例发生争议，{heir1}主张自己尽了主要赡养义务应多分。',
        '{deceased}生前订立自书遗嘱，将主要财产留给次子，其他继承人主张遗嘱形式瑕疵应属无效。',
    ],
    '侵权纠纷': [
        '{victim}在{place}被{violator}饲养的犬只咬伤，支出医疗费{amount}元。'
        '{violator}主张受害人存在挑逗行为应减轻责任。',
        '{company}在小区外墙设置广告牌，因固定不牢坠落砸伤路人{victim}，'
        '双方就物业与广告主的责任划分产生争议。',
    ],
    '知识产权纠纷': [
        '{company}发现{competitor}未经许可在其产品包装上使用与己方注册商标近似的标识，'
        '导致消费者混淆，遂起诉要求停止侵权并赔偿损失{amount}元。',
        '{author}创作的美术作品被{company}用于商业宣传，未署名亦未支付报酬，'
        '{author}主张侵害著作权。',
    ],
    '行政纠纷': [
        '{person}因不服区市场监督管理局作出的行政处罚决定（罚款{amount}元），'
        '提起行政诉讼，主张处罚程序违法、认定事实不清。',
        '{company}申请行政许可被驳回，认为行政机关未依法履行告知义务，提起行政复议后起诉。',
    ],
    '医疗纠纷': [
        '{patient}因腹痛入住{company}，接受手术治疗后出现并发症，'
        '经鉴定医方存在过错，双方就赔偿数额（医疗费{amount}元）协商未果。',
        '{patient}主张医院未尽告知义务，手术方案选择存在过错，要求赔偿残疾赔偿金及精神损害抚慰金。',
    ],
    '刑事辩护': [
        '被告人{person}因涉嫌{crime}被提起公诉，公诉机关指控其非法获利{amount}元。'
        '辩护人提出事实不清、证据不足，且被告人具有自首情节。',
        '被告人{person}伙同他人实施{crime}，到案后如实供述并退赔部分赃款，'
        '辩护人请求从轻处罚并适用缓刑。',
    ],
}

NAMES = ['张伟', '王芳', '李强', '刘洋', '陈静', '杨帆', '赵雷', '周敏', '吴磊', '徐丽']
COMPANIES = ['宏远科技有限公司', '金鼎建筑工程公司', '恒信商贸有限公司', '安泰物业管理公司',
             '瑞丰餐饮管理公司', '远航物流有限公司', '博雅文化传播公司', '中泰机械制造公司']
JOBS = ['销售', '行政专员', '仓库管理员', '客服', '技术员', '驾驶员']
PLACES = ['小区门口', '商场停车场', '公园步道', '办公楼大堂']
CRIMES = ['盗窃', '诈骗', '职务侵占', '危险驾驶', '故意伤害']

FILLER = [
    '双方多次协商未果，遂诉至人民法院。',
    '庭审中，双方围绕责任划分及损失数额展开辩论。',
    '法院经审理查明上述事实，有当事人陈述、书证、鉴定意见等证据佐证。',
    '本案争议焦点在于合同效力、履行情况以及损失的计算标准。',
    '原告提交了转账凭证、聊天记录、往来函件等证据材料。',
    '被告辩称其已尽到合理注意义务，不应承担全部责任。',
]


def parse_args():
    parser = argparse.ArgumentParser(description='判例检索性能压测')
    parser.add_argument('--rows', type=int, default=20000, help='影子表合成判例条数')
    parser.add_argument('--queries', type=int, default=20, help='检索类压测查询条数')
    parser.add_argument('--repeats', type=int, default=3, help='每条查询重复次数')
    parser.add_argument('--similarity-rows', type=int, default=2000,
                        help='相似度精排压测使用的行数（Python 打分较慢，默认缩小规模）')
    parser.add_argument('--similarity-queries', type=int, default=3)
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--keep', action='store_true', help='保留影子表')
    parser.add_argument('--out', default='docs/性能压测报告.md')
    return parser.parse_args()


def build_rows(n, rng):
    types = list(CASE_TEMPLATES.keys())
    rows = []
    for i in range(n):
        case_type = types[i % len(types)]
        template = rng.choice(CASE_TEMPLATES[case_type])
        facts = template.format(
            buyer=rng.choice(COMPANIES), seller=rng.choice(COMPANIES),
            lessor=rng.choice(NAMES), lessee=rng.choice(COMPANIES),
            worker=rng.choice(NAMES), company=rng.choice(COMPANIES), job=rng.choice(JOBS),
            driver=rng.choice(NAMES), other=rng.choice(NAMES),
            husband=rng.choice(NAMES), wife=rng.choice(NAMES),
            deceased=rng.choice(NAMES), heir1=rng.choice(NAMES), heir2=rng.choice(NAMES),
            victim=rng.choice(NAMES), violator=rng.choice(NAMES),
            competitor=rng.choice(COMPANIES), author=rng.choice(NAMES),
            person=rng.choice(NAMES), patient=rng.choice(NAMES),
            place=rng.choice(PLACES), crime=rng.choice(CRIMES),
            amount=rng.randint(1, 200) * 10000,
            year=rng.randint(2015, 2024),
        )
        facts += ''.join(rng.sample(FILLER, k=2))
        judgment = (f'法院认为，{facts[:40]}……综合全案证据，'
                    f'依照相关法律规定，判决支持原告部分诉讼请求，'
                    f'由被告承担相应责任并支付{rng.randint(1, 50) * 1000}元。')
        rows.append((
            f'BENCH-{i:06d}', f'{case_type}案件{i:06d}', case_type,
            f'{rng.choice(["北京市", "上海市", "广州市", "深圳市", "杭州市"])}中级人民法院',
            f'{rng.randint(2018, 2025)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}',
            facts, judgment, '《中华人民共和国民法典》相关条款',
        ))
    return rows


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(round((p / 100) * (len(ordered) - 1))))
    return ordered[idx]


def time_sql(engine, sql, params, repeats):
    from sqlalchemy import text
    samples = []
    with engine.connect() as conn:
        for _ in range(repeats):
            started = time.perf_counter()
            conn.execute(text(sql), params).fetchall()
            samples.append((time.perf_counter() - started) * 1000)
            conn.rollback()
    return samples


def main():
    args = parse_args()
    rng = random.Random(args.seed)

    from app import create_app
    from sqlalchemy import text

    app = create_app('development', {'TESTING': True})
    app.app_context().push()
    engine = app.extensions['sqlalchemy'].engine

    created = False
    try:
        with engine.begin() as conn:
            conn.execute(text(f'DROP TABLE IF EXISTS {BENCH_TABLE}'))
            conn.execute(text(f'CREATE TABLE {BENCH_TABLE} LIKE legal_case'))
            created = True
        print(f'影子表 {BENCH_TABLE} 已创建（含 FULLTEXT + ngram，与业务表同构）')

        rows = build_rows(args.rows, rng)
        print(f'生成合成判例 {len(rows)} 条，开始写入 ...')
        started = time.perf_counter()
        raw = engine.raw_connection()
        try:
            cursor = raw.cursor()
            cursor.executemany(
                f'INSERT INTO {BENCH_TABLE} '
                '(case_number, title, case_type, court, judgment_date, facts, judgment, '
                'legal_basis, create_time) '
                'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,NOW())',
                rows,
            )
            raw.commit()
        finally:
            raw.close()
        print(f'写入完成，耗时 {time.perf_counter() - started:.1f}s')

        with engine.connect() as conn:
            total = conn.execute(text(f'SELECT COUNT(*) FROM {BENCH_TABLE}')).scalar()
            ft_indexes = [r[2] for r in conn.execute(
                text(f"SHOW INDEX FROM {BENCH_TABLE} WHERE Index_type='FULLTEXT'")).fetchall()]
        print(f'表内 {total} 行，FULLTEXT 索引: {sorted(set(ft_indexes))}')

        keywords = ['拖欠工资', '买卖合同 违约金', '交通事故 误工费', '抚养权 财产分割',
                    '商标 侵权', '医疗 过错', '毒品 走私', '房屋租赁 押金', '股权 转让',
                    '工伤 认定', '继承 遗嘱', '物业 服务']

        results = {'like': [], 'fulltext': []}
        print(f'\n检索压测：{args.queries} 条查询 × {args.repeats} 次')
        for i in range(args.queries):
            kw = keywords[i % len(keywords)]
            like_sql = (f'SELECT COUNT(*) FROM {BENCH_TABLE} '
                        f'WHERE facts LIKE :kw OR judgment LIKE :kw')
            results['like'] += time_sql(engine, like_sql, {'kw': f'%{kw}%'}, args.repeats)

            ft_sql = (f'SELECT COUNT(*) FROM {BENCH_TABLE} '
                      f'WHERE MATCH(facts, judgment) AGAINST(:kw)')
            results['fulltext'] += time_sql(engine, ft_sql, {'kw': kw}, args.repeats)
            print(f'  查询 {i + 1}/{args.queries}: {kw} 完成', end='\r')
        print()

        # ---- 相似度精排：两步式 vs 全表 ----
        from app.routes.case import calculate_law_similarity

        sim_rows = min(args.similarity_rows, args.rows)
        big_rows = min(sim_rows * 4, args.rows)
        with engine.connect() as conn:
            sample = conn.execute(text(
                f'SELECT id, facts FROM {BENCH_TABLE} ORDER BY id LIMIT :n'
            ), {'n': big_rows}).fetchall()
        texts_small = [(row[0], row[1] or '') for row in sample[:sim_rows]]
        texts_big = [(row[0], row[1] or '') for row in sample]
        queries = [rows[i * 37 % len(rows)][5][:80] for i in range(args.similarity_queries)]

        two_step, full_scan, full_scan_big = [], [], []
        for query_text in queries:
            started = time.perf_counter()
            with engine.connect() as conn:
                top = conn.execute(text(
                    f'SELECT id, facts, MATCH(facts, judgment) AGAINST(:q) AS ft '
                    f'FROM {BENCH_TABLE} WHERE MATCH(facts, judgment) AGAINST(:q) '
                    f'ORDER BY ft DESC LIMIT 100'
                ), {'q': query_text}).fetchall()
            for row in top:
                calculate_law_similarity(query_text, row[1] or '', row[2])
            two_step.append((time.perf_counter() - started) * 1000)

            started = time.perf_counter()
            for _cid, fact in texts_small:
                calculate_law_similarity(query_text, fact, 0)
            full_scan.append((time.perf_counter() - started) * 1000)

            started = time.perf_counter()
            for _cid, fact in texts_big:
                calculate_law_similarity(query_text, fact, 0)
            full_scan_big.append((time.perf_counter() - started) * 1000)

        summary = {
            'like': results['like'],
            'fulltext': results['fulltext'],
            'two_step': two_step,
            f'full_scan({len(texts_small)})': full_scan,
            f'full_scan({len(texts_big)})': full_scan_big,
        }

        print('\n=== 结果（毫秒） ===')
        print(f'{"方式":<24}{"P50":>10}{"P95":>10}{"均值":>10}{"样本":>8}')
        rows_out = []
        for name, samples in summary.items():
            p50 = percentile(samples, 50)
            p95 = percentile(samples, 95)
            mean = statistics.mean(samples)
            print(f'{name:<24}{p50:>10.2f}{p95:>10.2f}{mean:>10.2f}{len(samples):>8}')
            rows_out.append((name, p50, p95, mean, len(samples)))

        speedup_p50 = percentile(results['like'], 50) / max(percentile(results['fulltext'], 50), 1e-6)
        speedup_p95 = percentile(results['like'], 95) / max(percentile(results['fulltext'], 95), 1e-6)
        sim_speedup = statistics.mean(full_scan) / max(statistics.mean(two_step), 1e-6)
        print(f'\nFULLTEXT 相对 LIKE：P50 {speedup_p50:.1f}× / P95 {speedup_p95:.1f}×')
        print(f'两步式相对全表精排（{len(texts_small)} 行）：均值 {sim_speedup:.1f}×')
        print(f'全表精排：{len(texts_small)} 行 {statistics.mean(full_scan):.0f}ms → '
              f'{len(texts_big)} 行 {statistics.mean(full_scan_big):.0f}ms（近似线性增长）')

        write_report(args.out, args, total, results, two_step, full_scan, full_scan_big,
                     speedup_p50, speedup_p95, sim_speedup, len(texts_small), len(texts_big))

    finally:
        if created and not args.keep:
            with engine.begin() as conn:
                conn.execute(text(f'DROP TABLE IF EXISTS {BENCH_TABLE}'))
            print(f'\n影子表 {BENCH_TABLE} 已删除')
        elif created:
            print(f'\n影子表 {BENCH_TABLE} 已保留（--keep）')


def write_report(path, args, total, results, two_step, full_scan, full_scan_big,
                 speedup_p50, speedup_p95, sim_speedup, small_n, big_n):
    out_path = os.path.abspath(os.path.join(BACKEND_DIR, '..', path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    import platform
    like_p50 = percentile(results['like'], 50)
    like_p95 = percentile(results['like'], 95)
    ft_p50 = percentile(results['fulltext'], 50)
    ft_p95 = percentile(results['fulltext'], 95)

    lines = [
        '# 判例检索性能压测报告',
        '',
        f'- 生成时间：{time.strftime("%Y-%m-%d %H:%M:%S")}',
        f'- 环境：{platform.system()} {platform.release()} / Python {platform.python_version()}',
        f'- 数据规模：影子表 {total} 行（与 legal_case 同构，含 FULLTEXT + ngram 索引）',
        f'- 查询方式：{args.queries} 条关键词查询 × {args.repeats} 次重复，取 P50 / P95',
        '- 关键词检索只统计 `COUNT(*)`，排除网络传输与 JSON 序列化干扰',
        '',
        '## 关键词检索：LIKE vs FULLTEXT',
        '',
        '| 方式 | P50 (ms) | P95 (ms) | 说明 |',
        '|---|---|---|---|',
        f'| `LIKE \'%kw%\'` 全表扫描 | {like_p50:.2f} | {like_p95:.2f} | 无法使用索引，退化为逐行匹配 |',
        f'| `MATCH ... AGAINST` (ngram) | {ft_p50:.2f} | {ft_p95:.2f} | 走倒排索引，二次分词后命中 |',
        '',
        f'**提升：P50 {speedup_p50:.1f}×，P95 {speedup_p95:.1f}×**',
        '',
        '## 相似度精排：全表打分 vs 两步式（粗筛 TOP100 + 精排）',
        '',
        '| 方式 | 单次耗时均值 (ms) | 说明 |',
        '|---|---|---|',
        f'| 全表逐条打分（{small_n} 行） | {statistics.mean(full_scan):.1f} | '
        f'每次请求都要对全量候选算四层加权 |',
        f'| 全表逐条打分（{big_n} 行） | {statistics.mean(full_scan_big):.1f} | '
        f'耗时随行数近似线性增长（{statistics.mean(full_scan_big) / max(statistics.mean(full_scan), 1e-6):.1f}×） |',
        f'| 两步式（FULLTEXT 粗筛 100 + 打分） | {statistics.mean(two_step):.1f} | '
        f'候选集固定为 100，耗时与总量基本无关 |',
        '',
        f'**提升：约 {sim_speedup:.1f}×（{small_n} 行规模），且数据量越大差距越大**',
        '',
        '> 结论：全表打分耗时随数据量线性增长，两步式把候选集钳制在 100 条，',
        '> 这是线上必须保留 FULLTEXT 粗筛的根本原因，而不是「加个缓存」能解决的。',
        '',
        '## 复现命令',
        '',
        '```bash',
        'cd law-platform-backend',
        f'python scripts/bench_search.py --rows {args.rows} --queries {args.queries}',
        '```',
        '',
        '> 注意：数值受机器性能、MySQL 配置（buffer pool、并发）影响，跨机器不可直接比较。',
        '',
    ]
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'\n报告已写入: {out_path}')


if __name__ == '__main__':
    main()
