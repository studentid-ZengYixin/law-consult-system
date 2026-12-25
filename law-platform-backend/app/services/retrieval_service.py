"""
统一全文召回层

背景：
    搜索栏相似推荐（/api/case/similar）和 AI 问答（ai_chat.keyword_search）各自实现了
    一份「手写联合 MATCH + 异常降级」的全文召回逻辑。那串手写 MATCH 是为绕开
    MySQL ERROR 1191（SQLAlchemy 的 .match() 会拆成两个独立 MATCH 子句，与联合
    FULLTEXT 索引不匹配）才这么写的，结果在两个文件里各存一份，容易改动不同步。

分层边界（重要）：
    召回层只负责「用给定查询串从库里捞出候选 + 返回原始全文分数」。
    - 查询预处理（如搜索栏把长问句压缩成法律术语）由调用方通过 preprocess 传入；
    - 分数映射（如 RAG 把原始 ft_score 映射到 0.5~0.9）属于排序层，不在这里做。
    这样搜索栏和 RAG 共用同一份 SQL 与降级逻辑，同时各自保留自己的排序策略。

行为等价说明：
    recall_cases / recall_knowledge 的 SELECT 字段顺序与历史实现完全一致，
    调用方按位置解包即可，不需要修改既有精排逻辑。
    与历史实现的两处差异，均为有意的修正：
      1）降级策略统一为 LIKE 匹配（原搜索栏降级为全表查询，会丢失相关性过滤）；
      2）排序补上 id 作为 tie-breaker。原实现只有 ORDER BY ft_score DESC，FULLTEXT
         打平时同分项顺序依赖执行计划，LIMIT 截断结果不可复现（分页场景还会导致
         跨页重复或漏数据）。补上 tie-breaker 后召回结果完全确定。
"""
import logging

from sqlalchemy import text

from app import db

logger = logging.getLogger(__name__)

# 判例召回返回的字段顺序（与历史实现保持一致）
CASE_FIELDS = (
    'id', 'case_number', 'title', 'case_type', 'court', 'judgment_date',
    'facts', 'judgment', 'legal_basis', 'create_time', 'ft_score',
)

# 知识召回返回的字段顺序
KNOWLEDGE_FIELDS = ('id', 'title', 'category', 'content', 'ft_score')


def _resolve_query(query, preprocess):
    """执行查询预处理；预处理结果为空时回退原始查询"""
    resolved = preprocess(query) if preprocess else query
    resolved = (resolved or '').strip()
    return resolved or (query or '').strip()


def recall_cases(query, case_type=None, limit=20, fill_to_limit=False, preprocess=None):
    """
    判例全文召回（搜索栏与 RAG 共用）

    :param query: 原始查询串
    :param case_type: 案件类型过滤（可选）
    :param limit: 召回条数
    :param fill_to_limit: 结果不足 limit 时是否按 id 倒序补齐
                          （搜索栏需要保证候选池大小，RAG 不需要）
    :param preprocess: 查询预处理函数，返回压缩后的查询串（搜索栏传法律术语压缩）
    :return: [(id, case_number, title, case_type, court, judgment_date,
               facts, judgment, legal_basis, create_time, ft_score), ...]
    """
    query = _resolve_query(query, preprocess)
    if not query:
        return []

    sql = """
        SELECT id, case_number, title, case_type, court, judgment_date,
               facts, judgment, legal_basis, create_time,
               MATCH(facts, judgment) AGAINST(:q) AS ft_score
        FROM legal_case
        WHERE MATCH(facts, judgment) AGAINST(:q)
    """
    params = {'q': query}
    if case_type:
        sql += ' AND case_type = :case_type'
        params['case_type'] = case_type
    # id DESC 作为 tie-breaker：FULLTEXT 打平时（ft_score 相同）必须有确定的第二排序键，
    # 否则同分项的返回顺序取决于 MySQL 执行计划，LIMIT 截断结果不可复现，评测数字会抖动
    sql += " ORDER BY ft_score DESC, id DESC LIMIT :limit"
    params['limit'] = limit

    try:
        rows = [tuple(row) for row in db.session.execute(text(sql), params).fetchall()]
    except Exception as exc:
        logger.warning('FULLTEXT 判例召回不可用，降级 LIKE 匹配: %s', str(exc)[:160])
        db.session.rollback()
        rows = _like_cases(query, case_type, limit)

    # 候选池补齐：搜索栏靠它保证粗筛数量充足（FULLTEXT 命中不足或降级时都不会空手）
    if fill_to_limit and len(rows) < limit:
        rows.extend(_supplement_cases([row[0] for row in rows], case_type, limit - len(rows)))
    return rows


def recall_knowledge(query, limit=20, preprocess=None):
    """
    法律知识全文召回

    :return: [(id, title, category, content, ft_score), ...]
    """
    query = _resolve_query(query, preprocess)
    if not query:
        return []

    sql = """
        SELECT id, title, category, content,
               MATCH(title, content) AGAINST(:q) AS ft_score
        FROM legal_knowledge
        WHERE MATCH(title, content) AGAINST(:q)
        ORDER BY ft_score DESC, id DESC
        LIMIT :limit
    """
    try:
        return [tuple(row) for row in
                db.session.execute(text(sql), {'q': query, 'limit': limit}).fetchall()]
    except Exception as exc:
        logger.warning('FULLTEXT 知识召回不可用，降级 LIKE 匹配: %s', str(exc)[:160])
        db.session.rollback()
        return _like_knowledge(query, limit)


def _case_tuple(case, ft_score=0.0):
    return (case.id, case.case_number, case.title, case.case_type, case.court,
            case.judgment_date, case.facts, case.judgment, case.legal_basis,
            case.create_time, ft_score)


def _like_cases(query, case_type, limit):
    """FULLTEXT 不可用时的兜底：LIKE 模糊匹配"""
    from app.models import LegalCase

    keyword = query.strip()[:20]
    if not keyword:
        return []
    q = LegalCase.query
    if case_type:
        q = q.filter_by(case_type=case_type)
    like = f'%{keyword}%'
    rows = q.filter(LegalCase.title.like(like) | LegalCase.facts.like(like)).limit(limit).all()
    return [_case_tuple(case) for case in rows]


def _supplement_cases(exclude_ids, case_type, need):
    """FULLTEXT 命中不足时按 id 倒序补齐（搜索栏用）"""
    from app.models import LegalCase

    if need <= 0:
        return []
    q = LegalCase.query
    if case_type:
        q = q.filter_by(case_type=case_type)
    if exclude_ids:
        q = q.filter(~LegalCase.id.in_(exclude_ids))
    rows = q.order_by(LegalCase.id.desc()).limit(need).all()
    return [_case_tuple(case) for case in rows]


def _like_knowledge(query, limit):
    from app.models import LegalKnowledge

    keyword = query.strip()[:20]
    if not keyword:
        return []
    like = f'%{keyword}%'
    rows = (LegalKnowledge.query
            .filter(LegalKnowledge.title.like(like) | LegalKnowledge.content.like(like))
            .limit(limit).all())
    return [(k.id, k.title, k.category, k.content, 0.0) for k in rows]
