"""
数据统计模块路由文件
包含咨询数据概览、案件类型分布、咨询趋势、律师领域分布、委托状态分布等统计接口
仅限管理员角色访问，返回数据直接兼容ECharts渲染
"""
from datetime import datetime, timedelta
from flask import Blueprint
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func
from app import db
from app.models import ConsultSession, ConsultMessage, LegalCase, LawyerProfile, CaseEntrust, User
from app.utils.response import Result
from app.utils.auth_decorator import role_required

# 创建统计蓝图
stats_bp = Blueprint('stats', __name__, url_prefix='/api/stats')

# 委托状态中文映射
ENTRUST_STATUS_MAP = {
    'pending': '待确认',
    'accepted': '已接受',
    'processing': '办理中',
    'completed': '已完成',
    'canceled': '已取消'
}


def get_date_range(days=30):
    """
    获取近N天的日期范围
    返回 (开始日期, 结束日期, 日期列表)
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days - 1)

    date_list = []
    current = start_date
    while current <= end_date:
        date_list.append(current.strftime('%Y-%m-%d'))
        current += timedelta(days=1)

    return start_date, end_date, date_list


# ==================== 接口1：咨询数据概览 ====================
@stats_bp.route('/overview', methods=['GET'])
@role_required('admin')
def get_consult_overview():
    """
    咨询数据概览接口
    请求方式：GET
    请求路径：/api/stats/overview
    访问权限：仅管理员

    返回咨询核心指标：
    - total_consult_session: 咨询会话总数量
    - today_new_consult: 今日新增咨询会话数
    - total_message: 咨询消息总条数
    """
    # 1. 统计咨询会话总数
    total_consult_session = db.session.query(func.count(ConsultSession.id)).scalar()

    # 2. 统计今日新增咨询会话数
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_new_consult = db.session.query(func.count(ConsultSession.id)).filter(
        ConsultSession.create_time >= today_start
    ).scalar()

    # 3. 统计消息总条数
    total_message = db.session.query(func.count(ConsultMessage.id)).scalar()

    return Result.success(data={
        'total_consult_session': total_consult_session or 0,
        'today_new_consult': today_new_consult or 0,
        'total_message': total_message or 0
    }, msg='获取成功')


# ==================== 接口2：案件类型分布统计 ====================
@stats_bp.route('/case-type', methods=['GET'])
@role_required('admin')
def get_case_type_distribution():
    """
    案件类型分布统计接口
    请求方式：GET
    请求路径：/api/stats/case-type
    访问权限：仅管理员

    返回数据适配ECharts饼图：
    [{ "name": "合同纠纷", "value": 45 }, ...]
    """
    # 按案件类型分组统计
    results = db.session.query(
        LegalCase.case_type,
        func.count(LegalCase.id).label('count')
    ).filter(
        LegalCase.case_type.isnot(None),
        LegalCase.case_type != ''
    ).group_by(
        LegalCase.case_type
    ).order_by(
        func.count(LegalCase.id).desc()
    ).all()

    # 整理为ECharts饼图格式
    data = [{'name': row[0], 'value': row[1]} for row in results]

    return Result.success(data=data, msg='获取成功')


# ==================== 接口3：咨询趋势统计（近30天） ====================
@stats_bp.route('/consult-trend', methods=['GET'])
@role_required('admin')
def get_consult_trend():
    """
    咨询趋势统计接口
    请求方式：GET
    请求路径：/api/stats/consult-trend
    访问权限：仅管理员

    返回近30天每日新增咨询会话量，适配ECharts折线图：
    {
      "xAxis": ["2024-01-01", "2024-01-02", ...],
      "series": [12, 8, ...]
    }
    """
    # 获取近30天日期范围
    start_date, end_date, date_list = get_date_range(30)

    # 查询近30天按日期分组的咨询量
    # 使用DATE_FORMAT按东八区日期分组
    results = db.session.query(
        func.date(ConsultSession.create_time).label('consult_date'),
        func.count(ConsultSession.id).label('count')
    ).filter(
        ConsultSession.create_time >= start_date,
        ConsultSession.create_time <= end_date + timedelta(days=1)
    ).group_by(
        func.date(ConsultSession.create_time)
    ).all()

    # 构建日期->数量的字典
    count_map = {}
    for row in results:
        if row[0]:
            date_str = row[0].strftime('%Y-%m-%d')
            count_map[date_str] = row[1]

    # 补零：确保每一天都有数据
    series_data = [count_map.get(date, 0) for date in date_list]

    return Result.success(data={
        'xAxis': date_list,
        'series': series_data
    }, msg='获取成功')


# ==================== 接口4：律师执业领域分布统计 ====================
@stats_bp.route('/lawyer-field', methods=['GET'])
@role_required('admin')
def get_lawyer_field_distribution():
    """
    律师执业领域分布统计接口
    请求方式：GET
    请求路径：/api/stats/lawyer-field
    访问权限：仅管理员

    返回数据适配ECharts柱状图：
    {
      "xAxis": ["合同纠纷", "劳动争议", ...],
      "series": [15, 12, ...]
    }
    """
    # 按执业领域分组统计律师人数
    results = db.session.query(
        LawyerProfile.practice_field,
        func.count(LawyerProfile.id).label('count')
    ).filter(
        LawyerProfile.practice_field.isnot(None),
        LawyerProfile.practice_field != ''
    ).group_by(
        LawyerProfile.practice_field
    ).order_by(
        func.count(LawyerProfile.id).desc()
    ).all()

    # 整理为ECharts柱状图格式
    xAxis = [row[0] for row in results]
    series = [row[1] for row in results]

    return Result.success(data={
        'xAxis': xAxis,
        'series': series
    }, msg='获取成功')


# ==================== 接口5：委托状态分布统计 ====================
@stats_bp.route('/entrust-status', methods=['GET'])
@role_required('admin')
def get_entrust_status_distribution():
    """
    委托状态分布统计接口
    请求方式：GET
    请求路径：/api/stats/entrust-status
    访问权限：仅管理员

    返回数据适配ECharts环形图：
    [{ "name": "待确认", "value": 8, "status": "pending" }, ...]
    """
    # 按状态分组统计委托数量
    results = db.session.query(
        CaseEntrust.status,
        func.count(CaseEntrust.id).label('count')
    ).group_by(
        CaseEntrust.status
    ).all()

    # 整理为ECharts环形图格式，包含中文名称和英文编码
    data = []
    for row in results:
        status_code = row[0]
        count = row[1]
        status_name = ENTRUST_STATUS_MAP.get(status_code, status_code)
        data.append({
            'name': status_name,
            'value': count,
            'status': status_code
        })

    # 按固定顺序排列（pending -> accepted -> processing -> completed -> canceled）
    data.sort(key=lambda x: list(ENTRUST_STATUS_MAP.keys()).index(x['status']) if x['status'] in ENTRUST_STATUS_MAP else 999)

    return Result.success(data=data, msg='获取成功')


# ==================== 接口6：律师首页业务统计 ====================
@stats_bp.route('/lawyer-home', methods=['GET'])
@jwt_required()
def get_lawyer_home_stats():
    """
    律师首页业务统计接口
    请求方式：GET
    请求路径：/api/stats/lawyer-home
    访问权限：登录律师

    返回当前律师的业务统计数据：
    - unread_message_count: 未读咨询消息总数
    - pending_entrust_count: 待审核委托申请数
    - processing_case_count: 在办案件总数（accepted + processing）
    """
    current_user_id = int(get_jwt_identity())

    # 校验角色
    current_user = User.query.get(current_user_id)
    if not current_user or current_user.role != 'lawyer':
        return Result.error(msg='无权限访问', code=403)

    # 1. 统计未读咨询消息数（用户发送的、未读的、属于该律师的会话）
    unread_message_count = db.session.query(func.count(ConsultMessage.id)).join(
        ConsultSession, ConsultMessage.session_id == ConsultSession.id
    ).filter(
        ConsultSession.lawyer_id == current_user_id,
        ConsultMessage.sender_type == 'user',
        ConsultMessage.is_read == False
    ).scalar()

    # 2. 统计待审核委托申请数（pending状态总数）
    pending_entrust_count = db.session.query(func.count(CaseEntrust.id)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'pending'
    ).scalar()

    # 3. 统计待审核委托未读数量（pending状态且律师未读）
    pending_entrust_unread = db.session.query(func.count(CaseEntrust.id)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'pending',
        CaseEntrust.is_lawyer_read == False
    ).scalar()

    # 4. 统计在办案件总数（accepted + processing）
    processing_case_count = db.session.query(func.count(CaseEntrust.id)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status.in_(['accepted', 'processing'])
    ).scalar()

    return Result.success(data={
        'unread_message_count': unread_message_count or 0,
        'pending_entrust_count': pending_entrust_count or 0,
        'pending_entrust_unread': pending_entrust_unread or 0,
        'processing_case_count': processing_case_count or 0
    }, msg='获取成功')


# ==================== 接口7：用户首页业务统计 ====================
@stats_bp.route('/user-home', methods=['GET'])
@jwt_required()
def get_user_home_stats():
    """
    用户首页业务统计接口
    请求方式：GET
    请求路径：/api/stats/user-home
    访问权限：登录用户

    返回当前用户的业务统计数据：
    - unread_message_count: 未读咨询消息总数（律师回复的、用户未读的）
    - unread_entrust_progress_count: 案件委托新进展数量（律师已处理的非pending状态委托）
    """
    current_user_id = int(get_jwt_identity())

    # 校验角色
    current_user = User.query.get(current_user_id)
    if not current_user or current_user.role != 'user':
        return Result.error(msg='无权限访问', code=403)

    # 1. 统计未读咨询消息数（律师发送的、未读的、属于该用户的会话）
    unread_message_count = db.session.query(func.count(ConsultMessage.id)).join(
        ConsultSession, ConsultMessage.session_id == ConsultSession.id
    ).filter(
        ConsultSession.user_id == current_user_id,
        ConsultMessage.sender_type == 'lawyer',
        ConsultMessage.is_read == False
    ).scalar()

    # 2. 统计案件委托新进展数量（非pending状态且用户未读的委托）
    unread_entrust_progress_count = db.session.query(func.count(CaseEntrust.id)).filter(
        CaseEntrust.user_id == current_user_id,
        CaseEntrust.status != 'pending',
        CaseEntrust.is_progress_read == False
    ).scalar()

    return Result.success(data={
        'unread_message_count': unread_message_count or 0,
        'unread_entrust_progress_count': unread_entrust_progress_count or 0
    }, msg='获取成功')


# ==================== 接口7：律师收益统计 ====================
@stats_bp.route('/lawyer-income', methods=['GET'])
@jwt_required()
def get_lawyer_income_stats():
    """
    律师收益统计接口
    请求方式：GET
    请求路径：/api/stats/lawyer-income
    访问权限：登录律师

    返回当前律师的收益统计数据：
    - total_income: 累计总收益（所有已完成案件）
    - month_income: 本月收益
    - year_income: 本年收益
    - monthly_list: 近12个月分月收益明细（适配ECharts柱状图）
    - case_list: 已办结案件收益明细列表
    """
    from datetime import datetime as dt
    current_user_id = int(get_jwt_identity())

    current_user = User.query.get(current_user_id)
    if not current_user or current_user.role != 'lawyer':
        return Result.error(msg='无权限访问', code=403)

    now = dt.now()

    # 1. 累计总收益
    total_income = db.session.query(func.sum(CaseEntrust.amount)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'completed'
    ).scalar() or 0

    # 2. 本月收益
    month_start = dt(now.year, now.month, 1)
    month_income = db.session.query(func.sum(CaseEntrust.amount)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'completed',
        CaseEntrust.update_time >= month_start
    ).scalar() or 0

    # 3. 本年收益
    year_start = dt(now.year, 1, 1)
    year_income = db.session.query(func.sum(CaseEntrust.amount)).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'completed',
        CaseEntrust.update_time >= year_start
    ).scalar() or 0

    # 4. 近12个月分月收益明细
    monthly_list = []
    monthly_xaxis = []
    for i in range(11, -1, -1):
        year = now.year
        month = now.month - i
        if month <= 0:
            month += 12
            year -= 1
        month_start_date = dt(year, month, 1)
        if month == 12:
            next_month_start = dt(year + 1, 1, 1)
        else:
            next_month_start = dt(year, month + 1, 1)

        month_total = db.session.query(func.sum(CaseEntrust.amount)).filter(
            CaseEntrust.lawyer_id == current_user_id,
            CaseEntrust.status == 'completed',
            CaseEntrust.update_time >= month_start_date,
            CaseEntrust.update_time < next_month_start
        ).scalar() or 0

        monthly_xaxis.append(f'{year}-{month:02d}')
        monthly_list.append(float(month_total))

    # 5. 已办结案件收益明细
    completed_cases = CaseEntrust.query.filter_by(
        lawyer_id=current_user_id,
        status='completed'
    ).order_by(CaseEntrust.update_time.desc()).all()

    case_list = []
    for case in completed_cases:
        user = User.query.get(case.user_id)
        case_list.append({
            'id': case.id,
            'title': case.title,
            'amount': float(case.amount) if case.amount else 0,
            'user_info': {
                'user_id': user.id,
                'username': user.username,
                'avatar': user.avatar
            } if user else None,
            'complete_time': case.update_time.strftime('%Y-%m-%d %H:%M:%S') if case.update_time else None
        })

    return Result.success(data={
        'total_income': float(total_income),
        'month_income': float(month_income),
        'year_income': float(year_income),
        'monthly_xaxis': monthly_xaxis,
        'monthly_list': monthly_list,
        'case_list': case_list
    }, msg='获取成功')


# ==================== 接口8：今日新增咨询会话统计 ====================
@stats_bp.route('/today/chat', methods=['GET'])
@role_required('admin')
def get_today_chat_stats():
    """
    今日新增咨询会话统计接口
    请求方式：GET
    请求路径：/api/stats/today/chat
    访问权限：仅管理员

    返回数据：
    - total: 今日新增咨询会话总数
    - list: 今日咨询会话明细列表
    """
    # 获取今日开始时间
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # 1. 统计今日新增咨询会话数
    total = db.session.query(func.count(ConsultSession.id)).filter(
        ConsultSession.create_time >= today_start
    ).scalar()

    # 2. 查询今日咨询会话明细
    sessions = ConsultSession.query.filter(
        ConsultSession.create_time >= today_start
    ).order_by(ConsultSession.create_time.desc()).all()

    session_list = []
    for session in sessions:
        # 委托人信息
        user = User.query.get(session.user_id)
        # 对接律师信息
        lawyer = User.query.get(session.lawyer_id)
        lawyer_profile = LawyerProfile.query.filter_by(user_id=session.lawyer_id).first()
        # 获取最新一条消息作为简要内容
        latest_message = ConsultMessage.query.filter_by(
            session_id=session.id
        ).order_by(ConsultMessage.create_time.desc()).first()

        session_list.append({
            'id': session.id,
            'create_time': session.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'user_info': {
                'user_id': user.id,
                'username': user.username
            } if user else None,
            'lawyer_info': {
                'user_id': lawyer.id,
                'real_name': lawyer_profile.real_name if lawyer_profile else lawyer.username
            } if lawyer else None,
            'latest_message': latest_message.content[:50] + '...' if latest_message and len(latest_message.content) > 50 else (latest_message.content if latest_message else '暂无消息')
        })

    return Result.success(data={
        'total': total or 0,
        'list': session_list
    }, msg='获取成功')


# ==================== 接口9：今日新增委托统计 ====================
@stats_bp.route('/today/contract', methods=['GET'])
@role_required('admin')
def get_today_contract_stats():
    """
    今日新增委托统计接口
    请求方式：GET
    请求路径：/api/stats/today/contract
    访问权限：仅管理员

    返回数据：
    - total: 今日新增委托总数
    - list: 今日委托明细列表
    """
    # 获取今日开始时间
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # 1. 统计今日新增委托数
    total = db.session.query(func.count(CaseEntrust.id)).filter(
        CaseEntrust.create_time >= today_start
    ).scalar()

    # 2. 查询今日委托明细
    entrusts = CaseEntrust.query.filter(
        CaseEntrust.create_time >= today_start
    ).order_by(CaseEntrust.create_time.desc()).all()

    entrust_list = []
    for entrust in entrusts:
        # 委托人信息
        user = User.query.get(entrust.user_id)
        # 承接律师信息
        lawyer = User.query.get(entrust.lawyer_id)
        lawyer_profile = LawyerProfile.query.filter_by(user_id=entrust.lawyer_id).first()

        entrust_list.append({
            'id': entrust.id,
            'create_time': entrust.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'title': entrust.title,
            'description': entrust.description[:50] + '...' if entrust.description and len(entrust.description) > 50 else (entrust.description or '暂无描述'),
            'status': entrust.status,
            'status_text': ENTRUST_STATUS_MAP.get(entrust.status, entrust.status),
            'user_info': {
                'user_id': user.id,
                'username': user.username
            } if user else None,
            'lawyer_info': {
                'user_id': lawyer.id,
                'real_name': lawyer_profile.real_name if lawyer_profile else lawyer.username
            } if lawyer else None
        })

    return Result.success(data={
        'total': total or 0,
        'list': entrust_list
    }, msg='获取成功')


# ==================== 接口10：今日新增用户统计 ====================
@stats_bp.route('/today/user', methods=['GET'])
@role_required('admin')
def get_today_user_stats():
    """
    今日新增普通用户统计接口
    请求方式：GET
    请求路径：/api/stats/today/user
    访问权限：仅管理员

    返回数据：
    - total: 今日新增普通用户总数
    - list: 今日注册用户明细列表
    """
    # 获取今日开始时间
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # 1. 统计今日新增普通用户数
    total = db.session.query(func.count(User.id)).filter(
        User.role == 'user',
        User.create_time >= today_start
    ).scalar()

    # 2. 查询今日注册用户明细
    users = User.query.filter(
        User.role == 'user',
        User.create_time >= today_start
    ).order_by(User.create_time.desc()).all()

    user_list = []
    for user in users:
        user_list.append({
            'user_id': user.id,
            'username': user.username,
            'phone': user.phone or '未填写',
            'create_time': user.create_time.strftime('%Y-%m-%d %H:%M:%S') if user.create_time else '-'
        })

    return Result.success(data={
        'total': total or 0,
        'list': user_list
    }, msg='获取成功')


# ==================== 接口11：今日新增律师统计 ====================
@stats_bp.route('/today/lawyer', methods=['GET'])
@role_required('admin')
def get_today_lawyer_stats():
    """
    今日新增律师统计接口
    请求方式：GET
    请求路径：/api/stats/today/lawyer
    访问权限：仅管理员

    返回数据：
    - total: 今日新增律师总数
    - list: 今日注册律师明细列表
    """
    # 获取今日开始时间
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # 1. 统计今日新增律师数（通过User表）
    total = db.session.query(func.count(User.id)).filter(
        User.role == 'lawyer',
        User.create_time >= today_start
    ).scalar()

    # 2. 查询今日注册律师明细
    lawyers = User.query.filter(
        User.role == 'lawyer',
        User.create_time >= today_start
    ).order_by(User.create_time.desc()).all()

    # 批量预取律师资料，避免 N+1 查询
    lawyer_ids = [lawyer.id for lawyer in lawyers]
    profiles = {
        p.user_id: p for p in LawyerProfile.query.filter(LawyerProfile.user_id.in_(lawyer_ids)).all()
    }

    lawyer_list = []
    for lawyer in lawyers:
        lawyer_profile = profiles.get(lawyer.id)
        lawyer_list.append({
            'user_id': lawyer.id,
            'real_name': lawyer_profile.real_name if lawyer_profile else lawyer.username,
            'phone': lawyer.phone or '未填写',
            'firm_name': lawyer_profile.firm_name if lawyer_profile else '未填写',
            'practice_field': lawyer_profile.practice_field if lawyer_profile else '未填写',
            'years_of_practice': lawyer_profile.practice_years if lawyer_profile and lawyer_profile.practice_years is not None else 0,
            'create_time': lawyer.create_time.strftime('%Y-%m-%d %H:%M:%S') if lawyer.create_time else '-'
        })

    return Result.success(data={
        'total': total or 0,
        'list': lawyer_list
    }, msg='获取成功')
