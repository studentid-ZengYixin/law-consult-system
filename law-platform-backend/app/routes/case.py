"""
案例检索模块路由文件
包含案件类型列表、关键词全文检索、相似判例推荐、判例详情、法律知识智能检索等接口
"""
import re
import math
from flask import Blueprint, request
from sqlalchemy import text
from datetime import datetime
from app import db
from app.models import LegalCase, LegalKnowledge
from app.utils.response import Result
from app.utils.auth_decorator import role_required

# 创建案例蓝图
case_bp = Blueprint('case', __name__, url_prefix='/api/case')


# ==================== 时间字段格式化 ====================
def format_time(value, fmt='%Y-%m-%d %H:%M:%S'):
    """
    把数据库返回的时间字段格式化成字符串。

    为什么需要它：原生 SQL 查询走 text() 时不经过 SQLAlchemy 的类型绑定，
    MySQL 返回 datetime、SQLite 返回 str，直接调用 strftime 会抛 AttributeError。
    统一在这里兼容，接口层不必关心驱动差异。
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value
    try:
        return value.strftime(fmt)
    except AttributeError:
        return str(value)

# ==================== 相似度权重（可配置、可评测） ====================
# 取值为 scripts/eval_similarity.py 网格搜索后的稳定区间（见 docs/评测报告.md）：
#   旧经验基线 0.35/0.35/0.15/0.15  NDCG@10=0.930，难样本 NDCG@10=0.860
#   当前默认 0.20/0.40/0.10/0.30   NDCG@10=0.978，难样本 NDCG@10=0.957
# 可通过环境变量 WEIGHT_* 或 Flask 配置 SIMILARITY_WEIGHTS 覆盖，无需改代码。
DEFAULT_WEIGHTS = {
    'keyword': 0.20,
    'semantic': 0.40,
    'element': 0.10,
    'fulltext': 0.30,
}


def get_similarity_weights():
    """优先读 Flask 配置，其次读模块默认值"""
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            weights = current_app.config.get('SIMILARITY_WEIGHTS')
            if weights:
                return weights
    except Exception:
        pass
    return DEFAULT_WEIGHTS


def set_similarity_weights(weights):
    """
    运行时覆盖默认权重（评测脚本 / 实验用）
    :raises ValueError: 权重项缺失或总和不为 1
    """
    global DEFAULT_WEIGHTS
    keys = ('keyword', 'semantic', 'element', 'fulltext')
    missing = [k for k in keys if k not in weights]
    if missing:
        raise ValueError(f'权重缺少字段: {missing}')
    total = sum(float(weights[k]) for k in keys)
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f'权重之和必须为 1.0，当前为 {total}')
    DEFAULT_WEIGHTS = {k: float(weights[k]) for k in keys}
    return DEFAULT_WEIGHTS


def get_rough_top_k():
    """两步式匹配的粗筛条数"""
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            return int(current_app.config.get('SIMILARITY_ROUGH_TOP_K', 100))
    except Exception:
        pass
    return 100


# ==================== 接口1：获取案件类型列表 ====================
@case_bp.route('/types', methods=['GET'])
def get_case_types():
    """
    获取案件类型列表接口
    请求方式：GET
    请求路径：/api/case/types
    访问权限：匿名可访问
    """
    types = db.session.query(LegalCase.case_type).filter(
        LegalCase.case_type.isnot(None),
        LegalCase.case_type != ''
    ).distinct().all()

    type_list = sorted([t[0] for t in types])
    return Result.success(data=type_list, msg='获取成功')


# ==================== 接口2：关键词全文检索判例 ====================
@case_bp.route('/search', methods=['GET'])
def search_cases():
    """
    关键词全文检索判例接口（基于 MySQL FULLTEXT 索引）
    请求方式：GET
    请求路径：/api/case/search
    访问权限：匿名可访问
    """
    # 1. 参数获取与校验
    keyword = request.args.get('keyword', '').strip()
    case_type = request.args.get('case_type', '').strip()

    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    try:
        page_size = int(request.args.get('page_size', 10))
        if page_size < 1:
            page_size = 10
        if page_size > 100:
            page_size = 100
    except ValueError:
        page_size = 10

    offset = (page - 1) * page_size

    # 2. 根据是否有关键词选择查询策略
    if keyword:
        # 有关键词：使用组合搜索策略（FULLTEXT + LIKE补充）
        # 策略：先用 FULLTEXT 自然语言模式搜索（更宽松），结果不足时补充 LIKE 模糊匹配
        try:
            # 构造更宽松的搜索词：将原关键词按2字拆分，增加匹配机会
            # 例如"孤子女共同分割" → "孤子 子女 女共 共同 同分 分割"
            search_terms = []
            if len(keyword) >= 2:
                for i in range(len(keyword) - 1):
                    search_terms.append(keyword[i:i+2])
            
            # 加入原词和关键词中提取的法律术语
            ft_keyword = keyword
            if search_terms:
                # 使用空格分隔的多词搜索，ngram分词下会匹配更多结果
                ft_keyword = ' '.join(search_terms[:20])  # 限制词数量
            
            sql = """
                SELECT id, case_number, title, case_type, court, judgment_date,
                       facts, judgment, legal_basis, create_time,
                       MATCH(facts, judgment) AGAINST(:keyword IN NATURAL LANGUAGE MODE) as ft_score
                FROM legal_case
                WHERE MATCH(facts, judgment) AGAINST(:keyword IN NATURAL LANGUAGE MODE)
            """
            count_sql = """
                SELECT COUNT(*) FROM legal_case
                WHERE MATCH(facts, judgment) AGAINST(:keyword IN NATURAL LANGUAGE MODE)
            """
            params = {'keyword': ft_keyword}

            if case_type:
                sql += " AND case_type = :case_type"
                count_sql += " AND case_type = :case_type"
                params['case_type'] = case_type

            # 按全文相关性分数降序，相同时按判决日期降序
            sql += " ORDER BY ft_score DESC, IFNULL(judgment_date, '9999-12-31') DESC, id DESC LIMIT :limit OFFSET :offset"
            params['limit'] = page_size
            params['offset'] = offset

            # 执行查询
            result = db.session.execute(text(sql), params)
            rows = result.fetchall()

            count_params = {'keyword': ft_keyword}
            if case_type:
                count_params['case_type'] = case_type
            count_result = db.session.execute(text(count_sql), count_params)
            total = count_result.scalar()
            
            # 如果 FULLTEXT 结果太少，补充 LIKE 模糊匹配的结果
            if total < 5:
                # 使用 LIKE 进行更宽松的匹配（匹配包含任意一个2字词组的记录）
                like_conditions = []
                like_params = {}
                param_idx = 0
                
                # 用原关键词的子串进行 LIKE 匹配
                # 取关键词中所有2字以上的连续片段
                like_keywords = []
                for length in range(2, min(len(keyword) + 1, 5)):
                    for i in range(len(keyword) - length + 1):
                        like_keywords.append(keyword[i:i+length])
                
                # 去重并限制数量
                like_keywords = list(set(like_keywords))[:10]
                
                if like_keywords:
                    like_conditions = []
                    for idx, kw in enumerate(like_keywords):
                        param_name = f'kw_{idx}'
                        like_conditions.append(f"(title LIKE :{param_name} OR facts LIKE :{param_name} OR judgment LIKE :{param_name})")
                        like_params[param_name] = f'%{kw}%'
                    
                    # 用 OR 连接：只要包含任意一个关键词片段就匹配
                    or_conditions = " OR ".join(like_conditions)
                    
                    if case_type:
                        where_clause = f"({or_conditions}) AND case_type = :case_type"
                        like_params['case_type'] = case_type
                    else:
                        where_clause = or_conditions
                    
                    like_sql = f"""
                        SELECT id, case_number, title, case_type, court, judgment_date,
                               facts, judgment, legal_basis, create_time,
                               0 as ft_score
                        FROM legal_case
                        WHERE {where_clause}
                        ORDER BY IFNULL(judgment_date, '9999-12-31') DESC, id DESC
                    """
                    
                    like_count_sql = f"""
                        SELECT COUNT(*) FROM legal_case WHERE {where_clause}
                    """
                    
                    try:
                        like_result = db.session.execute(text(like_sql), like_params)
                        like_rows = like_result.fetchall()
                        
                        like_count_result = db.session.execute(text(like_count_sql), like_params)
                        like_total = like_count_result.scalar()
                        
                        # 合并结果，去重（按 id 去重）
                        existing_ids = {row[0] for row in rows}
                        for like_row in like_rows:
                            if like_row[0] not in existing_ids:
                                rows.append(like_row)
                                existing_ids.add(like_row[0])
                        
                        total = max(total, like_total)
                        
                        # 重新排序（按相关性，然后按日期）
                        # 由于 LIKE 结果没有 ft_score，放在 FULLTEXT 结果后面
                        rows.sort(key=lambda x: (-x[10] if x[10] else 0, x[0]))
                        
                    except Exception as like_e:
                        import logging
                        logging.warning(f"LIKE 补充查询失败: {str(like_e)}")

            # 3. 整理返回字段（关键词检索静默返回 ft_score，前端无需展示）
            case_list = []
            for row in rows[:page_size]:
                case_id, case_number, title, case_type_val, court, judgment_date, facts, judgment, legal_basis, create_time, ft_score = row

                # 截取摘要（前200字）
                facts_summary = facts[:200] + '...' if facts and len(facts) > 200 else facts
                judgment_summary = judgment[:200] + '...' if judgment and len(judgment) > 200 else judgment

                case_list.append({
                    'id': case_id,
                    'case_number': case_number,
                    'title': title,
                    'case_type': case_type_val,
                    'court': court,
                    'judgment_date': format_time(judgment_date, '%Y-%m-%d'),
                    'facts_summary': facts_summary,
                    'judgment_summary': judgment_summary,
                    'ft_score': round(ft_score, 4) if ft_score else 0,  # 静默返回，前端不展示
                    'create_time': format_time(create_time)
                })
            
            # 修正 total 为实际去重后的总数（近似值）
            total = max(total, len(case_list))

        except Exception as e:
            # FULLTEXT 索引未创建时，降级为 LIKE 模糊匹配（向后兼容）
            # 注意：失败的语句会让当前事务进入 aborted 状态，必须先 rollback，
            # 否则后续降级查询会因 PendingRollbackError 直接 500
            import logging
            logging.warning(f"FULLTEXT 查询失败，降级为 LIKE 查询: {str(e)}")
            db.session.rollback()

            sql = """
                SELECT id, case_number, title, case_type, court, judgment_date,
                       facts, judgment, legal_basis, create_time
                FROM legal_case
                WHERE (title LIKE :keyword_like
                    OR facts LIKE :keyword_like
                    OR judgment LIKE :keyword_like
                    OR case_type LIKE :keyword_like
                    OR court LIKE :keyword_like)
            """
            count_sql = """
                SELECT COUNT(*) FROM legal_case
                WHERE (title LIKE :keyword_like
                    OR facts LIKE :keyword_like
                    OR judgment LIKE :keyword_like
                    OR case_type LIKE :keyword_like
                    OR court LIKE :keyword_like)
            """

            params = {'keyword_like': f'%{keyword}%'}

            if case_type:
                sql += " AND case_type = :case_type"
                count_sql += " AND case_type = :case_type"
                params['case_type'] = case_type

            sql += " ORDER BY IFNULL(judgment_date, '9999-12-31') DESC, id DESC LIMIT :limit OFFSET :offset"
            params['limit'] = page_size
            params['offset'] = offset

            result = db.session.execute(text(sql), params)
            rows = result.fetchall()

            count_result = db.session.execute(text(count_sql), params)
            total = count_result.scalar()

            case_list = []
            for row in rows:
                case_id, case_number, title, case_type_val, court, judgment_date, facts, judgment, legal_basis, create_time = row
                facts_summary = facts[:200] + '...' if facts and len(facts) > 200 else facts
                judgment_summary = judgment[:200] + '...' if judgment and len(judgment) > 200 else judgment

                case_list.append({
                    'id': case_id,
                    'case_number': case_number,
                    'title': title,
                    'case_type': case_type_val,
                    'court': court,
                    'judgment_date': format_time(judgment_date, '%Y-%m-%d'),
                    'facts_summary': facts_summary,
                    'judgment_summary': judgment_summary,
                    'ft_score': 0,  # LIKE 模式无全文分数
                    'create_time': format_time(create_time)
                })
    else:
        # 无关键词：普通分页查询（按日期倒序）
        sql = """
            SELECT id, case_number, title, case_type, court, judgment_date,
                   facts, judgment, legal_basis, create_time
            FROM legal_case
        """
        count_sql = "SELECT COUNT(*) FROM legal_case"
        params = {}

        if case_type:
            sql += " WHERE case_type = :case_type"
            count_sql += " WHERE case_type = :case_type"
            params['case_type'] = case_type

        sql += " ORDER BY IFNULL(judgment_date, '9999-12-31') DESC, id DESC LIMIT :limit OFFSET :offset"
        params['limit'] = page_size
        params['offset'] = offset

        result = db.session.execute(text(sql), params)
        rows = result.fetchall()

        count_result = db.session.execute(text(count_sql), {} if not case_type else {'case_type': case_type})
        total = count_result.scalar()

        case_list = []
        for row in rows:
            case_id, case_number, title, case_type_val, court, judgment_date, facts, judgment, legal_basis, create_time = row
            facts_summary = facts[:200] + '...' if facts and len(facts) > 200 else facts
            judgment_summary = judgment[:200] + '...' if judgment and len(judgment) > 200 else judgment

            case_list.append({
                'id': case_id,
                'case_number': case_number,
                'title': title,
                'case_type': case_type_val,
                'court': court,
                'judgment_date': format_time(judgment_date, '%Y-%m-%d'),
                'facts_summary': facts_summary,
                'judgment_summary': judgment_summary,
                'ft_score': 0,
                'create_time': format_time(create_time)
            })

    return Result.page_success(
        data_list=case_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口3：相似判例智能推荐 ====================
@case_bp.route('/similar', methods=['POST'])
def recommend_similar_cases():
    """
    相似判例智能推荐接口（两步式：FULLTEXT 粗筛 + 三层加权精排）
    请求方式：POST
    请求路径：/api/case/similar
    访问权限：匿名可访问
    """
    data = request.get_json()

    content = data.get('content', '').strip()
    case_type = data.get('case_type', '').strip()

    try:
        top_n = int(data.get('top_n', 10))
        if top_n < 1:
            top_n = 10
        if top_n > 50:
            top_n = 50
    except ValueError:
        top_n = 10

    if not content:
        return Result.error(msg='案情描述不能为空', code=400)

    # ===== 阶段1：粗筛（使用 FULLTEXT 全文检索快速筛选） =====
    try:
        rough_rows = []
        
        # 确定查询内容：长文本提取关键词，短文本直接使用
        query_content = content
        if len(content) > 10:
            # 从法律关键词库中提取匹配的关键词
            matched_keywords = []
            for category_keywords in LEGAL_KEYWORDS.values():
                for kw in category_keywords:
                    if kw in content:
                        matched_keywords.append(kw)
            
            # 如果提取到关键词，用关键词进行查询
            if matched_keywords:
                # 取前10个关键词用空格连接
                query_content = ' '.join(matched_keywords[:10])
        
        # FULLTEXT 粗筛：优先筛选出相关性最高的 TOP K 条（K 可配置，默认 100）
        rough_top_k = get_rough_top_k()
        rough_sql = """
            SELECT id, case_number, title, case_type, court, judgment_date,
                   facts, judgment, legal_basis, create_time,
                   MATCH(facts, judgment) AGAINST(:content) as ft_score
            FROM legal_case
            WHERE MATCH(facts, judgment) AGAINST(:content)
        """
        rough_params = {'content': query_content}

        if case_type:
            rough_sql += " AND case_type = :case_type"
            rough_params['case_type'] = case_type

        rough_sql += " ORDER BY ft_score DESC LIMIT :rough_limit"
        rough_params['rough_limit'] = rough_top_k

        rough_result = db.session.execute(text(rough_sql), rough_params)
        rough_rows = list(rough_result.fetchall())

        # 如果 FULLTEXT 结果不足 K 条，补充查询其他记录
        if len(rough_rows) < rough_top_k:
            # 获取已粗筛的 ID
            rough_ids = [row[0] for row in rough_rows]
            
            # 补充查询（非 FULLTEXT 匹配但按 ID 倒序）
            supplement_sql = """
                SELECT id, case_number, title, case_type, court, judgment_date,
                       facts, judgment, legal_basis, create_time, 0 as ft_score
                FROM legal_case
                WHERE id NOT IN :rough_ids
            """
            supplement_params = {'rough_ids': tuple(rough_ids) if rough_ids else (0,)}

            if case_type:
                supplement_sql += " AND case_type = :case_type"
                supplement_params['case_type'] = case_type

            supplement_sql += " ORDER BY id DESC LIMIT :limit"
            supplement_params['limit'] = rough_top_k - len(rough_rows)

            supplement_result = db.session.execute(text(supplement_sql), supplement_params)
            supplement_rows = supplement_result.fetchall()

            rough_rows = rough_rows + list(supplement_rows)

    except Exception as e:
        # FULLTEXT 索引未创建时，降级为全表查询
        import logging
        logging.warning(f"FULLTEXT 粗筛失败，降级为全表查询: {str(e)}")
        
        query = LegalCase.query
        if case_type:
            query = query.filter_by(case_type=case_type)
        cases_all = query.all()

        rough_rows = []
        for case in cases_all:
            rough_rows.append((
                case.id, case.case_number, case.title, case.case_type, case.court,
                case.judgment_date, case.facts, case.judgment, case.legal_basis,
                case.create_time, 0
            ))

    if not rough_rows:
        return Result.success(data=[], msg='暂无判例数据')

    # ===== 阶段2：精排（对粗筛结果执行三层加权计算） =====
    scored_cases = []
    for row in rough_rows:
        case_id, case_number, title, case_type_val, court, judgment_date, facts, judgment, legal_basis, create_time, ft_score = row
        case_text = facts or ''
        
        # 使用四层加权相似度计算（原有三层 + FULLTEXT 分数）
        total_score, keyword_score, semantic_score, element_score, fulltext_score = calculate_law_similarity(content, case_text, ft_score)
        scored_cases.append((row, total_score, keyword_score, semantic_score, element_score, fulltext_score))

    # 按总相似度降序排序
    scored_cases.sort(key=lambda x: x[1], reverse=True)

    # 取 top_n 条
    top_cases = scored_cases[:top_n]

    # 整理返回数据
    case_list = []
    for row, total_score, keyword_score, semantic_score, element_score, fulltext_score in top_cases:
        case_id, case_number, title, case_type_val, court, judgment_date, facts, judgment, legal_basis, create_time, ft_score = row
        facts_summary = (facts[:200] + '...') if facts and len(facts) > 200 else facts
        judgment_summary = (judgment[:200] + '...') if judgment and len(judgment) > 200 else judgment

        case_list.append({
            'id': case_id,
            'case_number': case_number,
            'title': title,
            'case_type': case_type_val,
            'court': court,
            'judgment_date': format_time(judgment_date, '%Y-%m-%d'),
            'facts_summary': facts_summary,
            'judgment_summary': judgment_summary,
            'similarity_score': round(total_score, 1),
            'keyword_score': round(keyword_score, 1),
            'semantic_score': round(semantic_score, 1),
            'element_score': round(element_score, 1),
            'fulltext_score': round(fulltext_score, 1),
            'create_time': format_time(create_time)
        })

    return Result.success(data=case_list, msg='获取成功')


# ==================== 法律专业词库 ====================

# 法律实体关键词库（案由、罪名、合同类型、标的、权责专有名词）
LEGAL_KEYWORDS = {
    # 合同纠纷类
    '合同纠纷': ['合同', '违约', '履行', '解除合同', '违约金', '赔偿金', '定金', '预付款', '标的物', '交付',
               '买卖合同', '借款合同', '租赁合同', '承揽合同', '建设工程合同', '运输合同', '技术合同',
               '保管合同', '仓储合同', '委托合同', '行纪合同', '居间合同', '担保合同', '抵押', '质押', '保证'],
    # 劳动争议类
    '劳动争议': ['劳动合同', '工资', '加班', '加班费', '经济补偿', '赔偿金', '工伤', '社会保险', '五险一金',
               '解除劳动关系', '辞退', '离职', '试用期', '竞业限制', '保密协议', '劳务派遣', '劳动仲裁'],
    # 交通事故类
    '交通事故': ['交通事故', '肇事', '追尾', '闯红灯', '酒驾', '醉驾', '逃逸', '交强险', '第三者责任险',
               '人身损害赔偿', '医疗费', '误工费', '护理费', '营养费', '交通费', '残疾赔偿金', '死亡赔偿金',
               '丧葬费', '被扶养人生活费', '精神损害抚慰金', '事故认定书', '责任认定'],
    # 婚姻家庭类
    '婚姻家庭': ['离婚', '结婚', '重婚', '同居', '财产分割', '夫妻共同财产', '婚前财产', '债务承担',
               '子女抚养', '抚养费', '抚养权', '探望权', '监护权', '赡养', '收养', '继承', '遗产', '遗嘱',
               '法定继承', '代位继承', '转继承'],
    # 刑事辩护类
    '刑事辩护': ['犯罪', '故意杀人', '故意伤害', '抢劫', '盗窃', '诈骗', '贪污', '受贿', '挪用公款',
               '职务侵占', '非法集资', '传销', '毒品', '走私', '放火', '爆炸', '投放危险物质',
               '交通肇事', '危险驾驶', '取保候审', '刑事拘留', '逮捕', '起诉', '审判', '缓刑', '假释',
               '减刑', '自首', '立功', '累犯', '共同犯罪', '主犯', '从犯', '胁从犯', '教唆犯'],
    # 知识产权类
    '知识产权': ['专利', '商标', '著作权', '版权', '侵权', '盗版', '仿冒', '知识产权', '发明', '实用新型',
               '外观设计', '商标注册', '驰名商标', '软件著作权', '商业秘密', '不正当竞争', '垄断'],
    # 房产纠纷类
    '房产纠纷': ['房屋买卖', '商品房', '二手房', '房屋租赁', '物业管理', '业主', '开发商', '交房', '逾期交房',
               '房产证', '过户', '产权', '土地使用权', '宅基地', '拆迁', '征收', '补偿安置', '建筑质量',
               '装修合同', '相邻权'],
    # 企业法律顾问类
    '企业法律顾问': ['公司', '法人', '股东', '股权', '股份', '董事会', '监事会', '股东会', '公司章程',
                   '公司设立', '公司变更', '公司注销', '破产', '清算', '重组', '并购', '投资', '融资',
                   '股权转让', '股东知情权', '公司盈余分配', '损害公司利益', '竞业禁止', '商业秘密保护']
}

# 案情要素词库
CASE_ELEMENTS = {
    '主体要素': ['原告', '被告', '上诉人', '被上诉人', '申请人', '被申请人', '甲方', '乙方',
                 '个人', '公司', '企业', '单位', '法人', '自然人', '个体工商户'],
    '过错要素': ['过错', '过失', '故意', '重大过失', '一般过失', '违约', '违法', '违规', '侵权',
                 '未尽义务', '不履行', '迟延履行', '不完全履行', '欺诈', '胁迫', '乘人之危',
                 '重大误解', '显失公平', '恶意串通'],
    '损害要素': ['损失', '损害', '伤害', '死亡', '伤残', '残疾', '医疗费', '误工费', '护理费',
                 '营养费', '财产损失', '精神损害', '经济损失', '可得利益损失', '直接损失',
                 '间接损失', '违约金', '赔偿金', '利息', '滞纳金'],
    '诉求要素': ['请求', '诉求', '主张', '要求', '判令', '裁定', '判决', '驳回', '支持',
                 '撤销', '变更', '解除', '确认', '给付', '赔偿', '返还', '支付', '履行',
                 '承担责任', '连带责任', '按份责任'],
    '责任要素': ['责任', '承担', '连带责任', '按份责任', '补充责任', '过错责任', '无过错责任',
                 '公平责任', '违约责任', '侵权责任', '缔约过失责任', '主要责任', '次要责任',
                 '同等责任', '全部责任', '无责任', '举证责任', '证明责任']
}


def tokenize(text):
    """
    中文分词：基于字符级 n-gram + 法律词汇匹配
    对短文本、单字、短句均有良好匹配效果
    """
    if not text:
        return []
    
    text = text.lower().strip()
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', '', text)
    
    if not text:
        return []
    
    tokens = []
    # 单字粒度
    for ch in text:
        tokens.append(ch)
    
    # 双字粒度（2-gram）
    for i in range(len(text) - 1):
        tokens.append(text[i:i+2])
    
    # 三字粒度（3-gram），文本足够长时加入
    if len(text) >= 3:
        for i in range(len(text) - 2):
            tokens.append(text[i:i+3])
    
    # 四字粒度（4-gram），文本足够长时加入
    if len(text) >= 4:
        for i in range(len(text) - 3):
            tokens.append(text[i:i+4])
    
    return tokens


def get_word_freq(text):
    """计算词频向量（字典形式）"""
    tokens = tokenize(text)
    freq = {}
    for token in tokens:
        freq[token] = freq.get(token, 0) + 1
    return freq


def cosine_similarity(text1, text2):
    """
    计算两个文本的余弦相似度（语义层）
    返回值范围：0 ~ 1，0为完全不相似，1为完全相同
    """
    freq1 = get_word_freq(text1)
    freq2 = get_word_freq(text2)
    
    if not freq1 or not freq2:
        return 0.0
    
    # 计算点积
    dot_product = 0.0
    all_words = set(freq1.keys()) & set(freq2.keys())
    for word in all_words:
        dot_product += freq1[word] * freq2[word]
    
    # 计算两个向量的模
    norm1 = math.sqrt(sum(v * v for v in freq1.values()))
    norm2 = math.sqrt(sum(v * v for v in freq2.values()))
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    return dot_product / (norm1 * norm2)


def extract_legal_keywords(text):
    """
    从文本中提取法律实体关键词
    返回匹配到的关键词集合
    """
    if not text:
        return set()
    
    matched = set()
    text_lower = text.lower()
    
    for category, keywords in LEGAL_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                matched.add(kw)
    
    return matched


def calculate_keyword_similarity(text1, text2):
    """
    第一层：法律实体关键词匹配分（满分40分）
    计算两段文本法律关键词的重合率
    """
    kw1 = extract_legal_keywords(text1)
    kw2 = extract_legal_keywords(text2)
    
    if not kw1 and not kw2:
        # 双方都没有法律关键词时，用字符重合率作为兜底
        char_set1 = set(text1)
        char_set2 = set(text2)
        if not char_set1 or not char_set2:
            return 0.0
        overlap = len(char_set1 & char_set2)
        union = len(char_set1 | char_set2)
        return (overlap / union) * 40 if union > 0 else 0.0
    
    if not kw1 or not kw2:
        # 只有一方有关键词，匹配度为0
        return 0.0
    
    # Jaccard相似度计算关键词重合率
    intersection = len(kw1 & kw2)
    union = len(kw1 | kw2)
    jaccard = intersection / union if union > 0 else 0
    
    return jaccard * 40


def extract_case_elements(text):
    """
    从文本中提取案情要素
    返回匹配到的要素集合
    """
    if not text:
        return set()
    
    matched = set()
    text_lower = text.lower()
    
    for category, elements in CASE_ELEMENTS.items():
        for elem in elements:
            if elem.lower() in text_lower:
                matched.add(elem)
    
    return matched


def calculate_element_similarity(text1, text2):
    """
    第三层：案情要素匹配分（满分20分）
    计算两段文本案情要素的重合率
    """
    elem1 = extract_case_elements(text1)
    elem2 = extract_case_elements(text2)
    
    if not elem1 and not elem2:
        # 双方都没有要素时，用关键句子重合率兜底
        sentences1 = set(re.findall(r'[\u4e00-\u9fa5]{4,}', text1))
        sentences2 = set(re.findall(r'[\u4e00-\u9fa5]{4,}', text2))
        if not sentences1 or not sentences2:
            return 0.0
        overlap = len(sentences1 & sentences2)
        union = len(sentences1 | sentences2)
        return (overlap / union) * 20 if union > 0 else 0.0
    
    if not elem1 or not elem2:
        return 0.0
    
    # Jaccard相似度计算要素重合率
    intersection = len(elem1 & elem2)
    union = len(elem1 | elem2)
    jaccard = intersection / union if union > 0 else 0
    
    return jaccard * 20


def calculate_law_similarity(text1, text2, ft_score=0, weights=None):
    """
    四层加权相似度总计算
    总分 = 关键词 * w_keyword + 语义 * w_semantic + 要素 * w_element + 全文 * w_fulltext
    各层先归一化到 0~1，再乘权重放大到 0~100，权重之和为 1 时总分天然不超过 100

    参数:
        weights: 可显式传入权重字典（评测脚本做网格搜索时使用）；
                 未传则优先读 Flask 配置 SIMILARITY_WEIGHTS，最后回退 DEFAULT_WEIGHTS
    返回: (total_score, keyword_score, semantic_score, element_score, fulltext_score)
    """
    w = weights or get_similarity_weights()

    # 第一层：法律实体关键词匹配（Jaccard，满分 40 归一化）
    keyword_ratio = calculate_keyword_similarity(text1, text2) / 40.0
    keyword_score = keyword_ratio * w['keyword'] * 100

    # 第二层：字符 n-gram 余弦（语义层，已归一化到 0~1）
    semantic_ratio = cosine_similarity(text1, text2)
    semantic_score = semantic_ratio * w['semantic'] * 100

    # 第三层：案情要素匹配（满分 20 归一化）
    element_ratio = calculate_element_similarity(text1, text2) / 20.0
    element_score = element_ratio * w['element'] * 100

    # 第四层：MySQL FULLTEXT 相关性分数（除以 3 封顶 15 后归一化）
    fulltext_ratio = min(ft_score / 3.0 / 15.0, 1.0) if ft_score and ft_score > 0 else 0.0
    fulltext_score = fulltext_ratio * w['fulltext'] * 100

    total_score = keyword_score + semantic_score + element_score + fulltext_score

    # 理论上不超过100，浮点精度兜底
    if total_score > 100:
        total_score = 100.0

    return total_score, keyword_score, semantic_score, element_score, fulltext_score


# ==================== 接口4：判例详情查询 ====================
@case_bp.route('/detail/<int:case_id>', methods=['GET'])
def get_case_detail(case_id):
    """
    判例详情查询接口
    请求方式：GET
    请求路径：/api/case/detail/<int:case_id>
    访问权限：匿名可访问
    """
    case = LegalCase.query.get(case_id)
    if not case:
        return Result.error(msg='判例不存在', code=400)

    detail = {
        'id': case.id,
        'case_number': case.case_number,
        'title': case.title,
        'case_type': case.case_type,
        'court': case.court,
        'judgment_date': case.judgment_date.strftime('%Y-%m-%d') if case.judgment_date else None,
        'facts': case.facts,
        'judgment': case.judgment,
        'legal_basis': case.legal_basis,
        'create_time': case.create_time.strftime('%Y-%m-%d %H:%M:%S') if case.create_time else None
    }

    return Result.success(data=detail, msg='获取成功')


# ==================== 接口5：法律知识智能检索（基于 MySQL FULLTEXT 索引） ====================
@case_bp.route('/knowledge', methods=['GET'])
def search_knowledge():
    """
    法律知识智能检索接口（基于 MySQL FULLTEXT 索引）
    请求方式：GET
    请求路径：/api/case/knowledge
    访问权限：匿名可访问
    """
    keyword = request.args.get('keyword', '').strip()
    category = request.args.get('category', '').strip()

    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    try:
        page_size = int(request.args.get('page_size', 10))
        if page_size < 1:
            page_size = 10
        if page_size > 100:
            page_size = 100
    except ValueError:
        page_size = 10

    offset = (page - 1) * page_size

    if keyword:
        try:
            search_terms = []
            if len(keyword) >= 2:
                for i in range(len(keyword) - 1):
                    search_terms.append(keyword[i:i+2])
            
            ft_keyword = keyword
            if search_terms:
                ft_keyword = ' '.join(search_terms[:20])
            
            sql = """
                SELECT id, title, category, content, create_time,
                       MATCH(title, content) AGAINST(:keyword IN NATURAL LANGUAGE MODE) as ft_score
                FROM legal_knowledge
                WHERE MATCH(title, content) AGAINST(:keyword IN NATURAL LANGUAGE MODE)
            """
            count_sql = """
                SELECT COUNT(*) FROM legal_knowledge
                WHERE MATCH(title, content) AGAINST(:keyword IN NATURAL LANGUAGE MODE)
            """
            params = {'keyword': ft_keyword}

            if category:
                sql += " AND category = :category"
                count_sql += " AND category = :category"
                params['category'] = category

            sql += " ORDER BY ft_score DESC, IFNULL(create_time, '9999-12-31') DESC, id DESC LIMIT :limit OFFSET :offset"
            params['limit'] = page_size
            params['offset'] = offset

            result = db.session.execute(text(sql), params)
            rows = result.fetchall()

            count_params = {'keyword': ft_keyword}
            if category:
                count_params['category'] = category
            count_result = db.session.execute(text(count_sql), count_params)
            total = count_result.scalar()
            
            if total < 5:
                like_keywords = []
                for length in range(2, min(len(keyword) + 1, 5)):
                    for i in range(len(keyword) - length + 1):
                        like_keywords.append(keyword[i:i+length])
                
                like_keywords = list(set(like_keywords))[:10]
                
                if like_keywords:
                    like_conditions = []
                    like_params = {}
                    for idx, kw in enumerate(like_keywords):
                        param_name = f'kw_{idx}'
                        like_conditions.append(f"(title LIKE :{param_name} OR content LIKE :{param_name})")
                        like_params[param_name] = f'%{kw}%'
                    
                    or_conditions = " OR ".join(like_conditions)
                    
                    if category:
                        where_clause = f"({or_conditions}) AND category = :category"
                        like_params['category'] = category
                    else:
                        where_clause = or_conditions
                    
                    like_sql = f"""
                        SELECT id, title, category, content, create_time,
                               0 as ft_score
                        FROM legal_knowledge
                        WHERE {where_clause}
                        ORDER BY IFNULL(create_time, '9999-12-31') DESC, id DESC
                    """
                    
                    like_count_sql = f"""
                        SELECT COUNT(*) FROM legal_knowledge WHERE {where_clause}
                    """
                    
                    try:
                        like_result = db.session.execute(text(like_sql), like_params)
                        like_rows = like_result.fetchall()
                        
                        like_count_result = db.session.execute(text(like_count_sql), like_params)
                        like_total = like_count_result.scalar()
                        
                        existing_ids = {row[0] for row in rows}
                        for like_row in like_rows:
                            if like_row[0] not in existing_ids:
                                rows.append(like_row)
                                existing_ids.add(like_row[0])
                        
                        total = max(total, like_total)
                        
                        rows.sort(key=lambda x: (-x[5] if x[5] else 0, x[0]))
                        
                    except Exception as like_e:
                        import logging
                        logging.warning(f"LIKE 补充查询失败: {str(like_e)}")

            knowledge_list = []
            for row in rows[:page_size]:
                knowledge_id, title, category_val, content, create_time, ft_score = row

                content_summary = content[:150] + '...' if content and len(content) > 150 else content

                knowledge_list.append({
                    'id': knowledge_id,
                    'title': title,
                    'category': category_val,
                    'content_summary': content_summary,
                    'ft_score': round(ft_score, 4) if ft_score else 0,
                    'create_time': format_time(create_time)
                })
            
            total = max(total, len(knowledge_list))

        except Exception as e:
            import logging
            logging.warning(f"FULLTEXT 查询失败，降级为 LIKE 查询: {str(e)}")
            db.session.rollback()

            sql = """
                SELECT id, title, category, content, create_time
                FROM legal_knowledge
                WHERE (title LIKE :keyword_like
                    OR content LIKE :keyword_like)
            """
            count_sql = """
                SELECT COUNT(*) FROM legal_knowledge
                WHERE (title LIKE :keyword_like
                    OR content LIKE :keyword_like)
            """

            params = {'keyword_like': f'%{keyword}%'}

            if category:
                sql += " AND category = :category"
                count_sql += " AND category = :category"
                params['category'] = category

            sql += " ORDER BY IFNULL(create_time, '9999-12-31') DESC, id DESC LIMIT :limit OFFSET :offset"
            params['limit'] = page_size
            params['offset'] = offset

            result = db.session.execute(text(sql), params)
            rows = result.fetchall()

            count_result = db.session.execute(text(count_sql), params)
            total = count_result.scalar()

            knowledge_list = []
            for row in rows:
                knowledge_id, title, category_val, content, create_time = row
                content_summary = content[:150] + '...' if content and len(content) > 150 else content

                knowledge_list.append({
                    'id': knowledge_id,
                    'title': title,
                    'category': category_val,
                    'content_summary': content_summary,
                    'ft_score': 0,
                    'create_time': format_time(create_time)
                })

    else:
        query = LegalKnowledge.query

        if category:
            query = query.filter(LegalKnowledge.category == category)

        query = query.order_by(LegalKnowledge.create_time.desc())

        total = query.count()
        offset = (page - 1) * page_size
        results = query.offset(offset).limit(page_size).all()

        knowledge_list = []
        for item in results:
            content_summary = item.content[:150] + '...' if item.content and len(item.content) > 150 else item.content

            knowledge_list.append({
                'id': item.id,
                'title': item.title,
                'category': item.category,
                'content_summary': content_summary,
                'ft_score': 0,
                'create_time': item.create_time.strftime('%Y-%m-%d %H:%M:%S') if item.create_time else None
            })

    return Result.page_success(
        data_list=knowledge_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口6：法律知识详情 ====================
@case_bp.route('/knowledge/detail/<int:knowledge_id>', methods=['GET'])
def get_knowledge_detail(knowledge_id):
    """
    法律知识详情接口
    请求方式：GET
    请求路径：/api/case/knowledge/detail/<knowledge_id>
    访问权限：匿名可访问
    """
    try:
        knowledge = LegalKnowledge.query.get(knowledge_id)
        if not knowledge:
            return Result.error(msg='法律知识不存在', code=404)

        return Result.success(data={
            'id': knowledge.id,
            'title': knowledge.title,
            'category': knowledge.category,
            'content': knowledge.content,
            'create_time': knowledge.create_time.strftime('%Y-%m-%d %H:%M:%S') if knowledge.create_time else None
        })
    except Exception as e:
        return Result.error(msg=f'获取详情失败: {str(e)}', code=500)


# ==================== 接口7：案例修改（管理员专属） ====================
@case_bp.route('/update', methods=['PUT'])
@role_required('admin')
def update_case():
    """
    案例修改接口
    请求方式：PUT
    请求路径：/api/case/update
    访问权限：仅admin管理员可调用
    """
    data = request.get_json()

    # 参数校验
    case_id = data.get('id')
    if not case_id:
        return Result.error(msg='案例ID不能为空', code=400)

    # 查询案例是否存在
    case = LegalCase.query.get(case_id)
    if not case:
        return Result.error(msg='判例不存在', code=400)

    # 更新字段
    title = data.get('title', '').strip()
    case_number = data.get('case_number', '').strip()
    case_type = data.get('case_type', '').strip()
    court = data.get('court', '').strip()
    judgment_date = data.get('judgment_date', '').strip()
    facts = data.get('facts', '').strip()
    judgment = data.get('judgment', '').strip()
    legal_basis = data.get('legal_basis', '').strip()

    # 必填字段校验
    if not title:
        return Result.error(msg='案件标题不能为空', code=400)
    if not case_number:
        return Result.error(msg='案号不能为空', code=400)
    if not case_type:
        return Result.error(msg='案件类型不能为空', code=400)
    if not facts:
        return Result.error(msg='案情事实不能为空', code=400)
    if not judgment:
        return Result.error(msg='判决结果不能为空', code=400)

    # 检查案号是否与其他案例重复
    existing_case = LegalCase.query.filter(
        LegalCase.case_number == case_number,
        LegalCase.id != case_id
    ).first()
    if existing_case:
        return Result.error(msg='案号已存在，请使用不同的案号', code=400)

    # 更新案例数据
    case.title = title
    case.case_number = case_number
    case.case_type = case_type
    case.court = court
    case.facts = facts
    case.judgment = judgment
    case.legal_basis = legal_basis

    # 处理判决日期
    if judgment_date:
        try:
            case.judgment_date = datetime.strptime(judgment_date, '%Y-%m-%d').date()
        except ValueError:
            return Result.error(msg='判决日期格式错误，请使用YYYY-MM-DD格式', code=400)
    else:
        case.judgment_date = None

    try:
        db.session.commit()
        return Result.success(msg='案例修改成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='修改失败：' + str(e), code=500)


# ==================== 接口7：案例删除（管理员专属） ====================
@case_bp.route('/delete/<int:case_id>', methods=['DELETE'])
@role_required('admin')
def delete_case(case_id):
    """
    案例删除接口
    请求方式：DELETE
    请求路径：/api/case/delete/<int:case_id>
    访问权限：仅admin管理员可调用
    """
    # 查询案例是否存在
    case = LegalCase.query.get(case_id)
    if not case:
        return Result.error(msg='判例不存在', code=400)

    try:
        db.session.delete(case)
        db.session.commit()
        return Result.success(msg='删除成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='删除失败：' + str(e), code=500)


# ==================== 接口8：新增知识库（管理员专属） ====================
@case_bp.route('/knowledge/add', methods=['POST'])
@role_required('admin')
def add_knowledge():
    """
    新增知识库接口
    请求方式：POST
    请求路径：/api/case/knowledge/add
    访问权限：仅admin管理员可调用
    """
    data = request.get_json()

    title = data.get('title', '').strip()
    category = data.get('category', '').strip()
    content = data.get('content', '').strip()

    if not title:
        return Result.error(msg='知识标题不能为空', code=400)
    if not category:
        return Result.error(msg='知识分类不能为空', code=400)
    if not content:
        return Result.error(msg='正文内容不能为空', code=400)

    new_knowledge = LegalKnowledge(
        title=title,
        category=category,
        content=content,
        create_time=datetime.now()
    )

    try:
        db.session.add(new_knowledge)
        db.session.commit()
        return Result.success(data={'id': new_knowledge.id}, msg='新增成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='新增失败：' + str(e), code=500)


# ==================== 接口9：编辑知识库（管理员专属） ====================
@case_bp.route('/knowledge/update/<int:knowledge_id>', methods=['PUT'])
@role_required('admin')
def update_knowledge(knowledge_id):
    """
    编辑知识库接口
    请求方式：PUT
    请求路径：/api/case/knowledge/update/<int:knowledge_id>
    访问权限：仅admin管理员可调用
    """
    data = request.get_json()

    knowledge = LegalKnowledge.query.get(knowledge_id)
    if not knowledge:
        return Result.error(msg='法律知识不存在', code=404)

    title = data.get('title', '').strip()
    category = data.get('category', '').strip()
    content = data.get('content', '').strip()

    if not title:
        return Result.error(msg='知识标题不能为空', code=400)
    if not category:
        return Result.error(msg='知识分类不能为空', code=400)
    if not content:
        return Result.error(msg='正文内容不能为空', code=400)

    knowledge.title = title
    knowledge.category = category
    knowledge.content = content

    try:
        db.session.commit()
        return Result.success(msg='修改成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='修改失败：' + str(e), code=500)


# ==================== 接口10：删除知识库（管理员专属） ====================
@case_bp.route('/knowledge/delete/<int:knowledge_id>', methods=['DELETE'])
@role_required('admin')
def delete_knowledge(knowledge_id):
    """
    删除知识库接口
    请求方式：DELETE
    请求路径：/api/case/knowledge/delete/<int:knowledge_id>
    访问权限：仅admin管理员可调用
    """
    knowledge = LegalKnowledge.query.get(knowledge_id)
    if not knowledge:
        return Result.error(msg='法律知识不存在', code=404)

    try:
        db.session.delete(knowledge)
        db.session.commit()
        return Result.success(msg='删除成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='删除失败：' + str(e), code=500)
