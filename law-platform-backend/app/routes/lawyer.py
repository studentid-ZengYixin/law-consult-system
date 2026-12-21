"""
律师模块路由文件
包含律师列表、律师详情、执业领域列表、律师信息编辑等接口
"""
from datetime import datetime, date
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import or_, func
from app import db
from app.models import User, LawyerProfile, ConsultSession, CaseEntrust
from app.utils.response import Result

# 创建律师蓝图
lawyer_bp = Blueprint('lawyer', __name__, url_prefix='/api/lawyer')


# ==================== 接口1：律师列表分页查询 ====================
@lawyer_bp.route('/list', methods=['GET'])
def get_lawyer_list():
    """
    律师列表分页查询接口
    请求方式：GET
    请求路径：/api/lawyer/list
    访问权限：匿名可访问（无需登录）

    请求参数（Query 查询参数）：
    - page：整数，选填，默认值 1，页码
    - page_size：整数，选填，默认值 10，每页条数
    - practice_field：字符串，选填，执业领域精准筛选
    - keyword：字符串，选填，关键词模糊搜索
    - sort：字符串，选填，排序方式，可选值 rating / practice_years，默认 rating
    """
    # 1. 参数校验与默认值处理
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
            page_size = 100  # 防止恶意拉取全量数据
    except ValueError:
        page_size = 10

    practice_field = request.args.get('practice_field', '').strip()
    keyword = request.args.get('keyword', '').strip()
    region = request.args.get('region', '').strip()
    sort = request.args.get('sort', 'rating').strip()

    # 2. 构造查询语句，使用JOIN关联查询
    query = db.session.query(LawyerProfile, User).join(
        User, LawyerProfile.user_id == User.id
    )

    # 3. 筛选条件拼接
    # 执业领域精准筛选
    if practice_field:
        query = query.filter(LawyerProfile.practice_field == practice_field)

    # 地区精准筛选
    if region:
        query = query.filter(LawyerProfile.region == region)

    # 关键词模糊搜索（匹配real_name、firm_name、introduction、practice_field四个字段）
    if keyword:
        search_pattern = f'%{keyword}%'
        query = query.filter(
            or_(
                LawyerProfile.real_name.like(search_pattern),
                LawyerProfile.firm_name.like(search_pattern),
                LawyerProfile.introduction.like(search_pattern),
                LawyerProfile.practice_field.like(search_pattern)
            )
        )

    # 4. 排序逻辑
    if sort == 'practice_years':
        query = query.order_by(LawyerProfile.practice_years.desc())
    else:
        # 默认按评分降序，参数非法时也使用默认排序
        query = query.order_by(LawyerProfile.rating.desc())

    # 5. 执行分页查询，计算总条数
    total = query.count()
    offset = (page - 1) * page_size
    results = query.offset(offset).limit(page_size).all()

    # 6. 整理返回字段
    lawyer_list = []
    for lawyer_profile, user in results:
        # introduction截取前100字作为摘要
        introduction_summary = ''
        if lawyer_profile.introduction:
            introduction_summary = lawyer_profile.introduction[:100]
            if len(lawyer_profile.introduction) > 100:
                introduction_summary += '...'

        lawyer_list.append({
            'id': lawyer_profile.id,
            'user_id': lawyer_profile.user_id,
            'real_name': lawyer_profile.real_name,
            'avatar': user.avatar,
            'practice_field': lawyer_profile.practice_field,
            'practice_years': lawyer_profile.practice_years,
            'firm_name': lawyer_profile.firm_name,
            'region': lawyer_profile.region,
            'rating': lawyer_profile.rating,
            'case_count': lawyer_profile.case_count,
            'introduction': introduction_summary
        })

    # 7. 使用Result.page_success()返回分页结果
    return Result.page_success(
        data_list=lawyer_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口2：律师详情查询 ====================
@lawyer_bp.route('/detail/<int:lawyer_id>', methods=['GET'])
def get_lawyer_detail(lawyer_id):
    """
    律师详情查询接口
    请求方式：GET
    请求路径：/api/lawyer/detail/<int:lawyer_id>
    访问权限：匿名可访问

    路径参数：lawyer_id 律师表主键ID
    """
    # 1. 关联查询LawyerProfile和User表
    result = db.session.query(LawyerProfile, User).join(
        User, LawyerProfile.user_id == User.id
    ).filter(LawyerProfile.id == lawyer_id).first()

    # 2. 律师不存在时返回错误
    if not result:
        return Result.error(msg='该律师信息不存在', code=400)

    lawyer_profile, user = result

    # 3. 合并用户基础信息与律师详情，整合成单个对象返回
    detail = {
        # 用户信息
        'user_id': user.id,
        'username': user.username,
        'avatar': user.avatar,
        'phone': user.phone,
        'email': user.email,
        # 律师信息
        'id': lawyer_profile.id,
        'real_name': lawyer_profile.real_name,
        'license_number': lawyer_profile.license_number,
        'practice_field': lawyer_profile.practice_field,
        'practice_years': lawyer_profile.practice_years,
        'firm_name': lawyer_profile.firm_name,
        'region': lawyer_profile.region,
        'introduction': lawyer_profile.introduction,
        'rating': lawyer_profile.rating,
        'case_count': lawyer_profile.case_count,
        'create_time': lawyer_profile.create_time.strftime('%Y-%m-%d %H:%M:%S')
    }

    return Result.success(data=detail, msg='获取成功')


# ==================== 接口3：执业领域列表 ====================
@lawyer_bp.route('/fields', methods=['GET'])
def get_practice_fields():
    """
    执业领域列表接口
    请求方式：GET
    请求路径：/api/lawyer/fields
    访问权限：匿名可访问
    """
    # 1. 查询LawyerProfile表中所有practice_field字段值，去重
    fields = db.session.query(LawyerProfile.practice_field).filter(
        LawyerProfile.practice_field.isnot(None),
        LawyerProfile.practice_field != ''
    ).distinct().all()

    # 2. 提取字段值并排序
    field_list = sorted([field[0] for field in fields])

    return Result.success(data=field_list, msg='获取成功')


# ==================== 接口4：律师信息编辑更新 ====================
@lawyer_bp.route('/update/<int:lawyer_id>', methods=['PUT'])
@jwt_required()
def update_lawyer_info(lawyer_id):
    """
    律师信息编辑更新接口
    请求方式：PUT
    请求路径：/api/lawyer/update/<int:lawyer_id>
    访问权限：管理员、对应律师本人

    路径参数：lawyer_id 律师表主键ID

    请求参数（JSON Body）：
    - real_name：字符串，选填，真实姓名
    - license_number：字符串，选填，执业证号
    - practice_field：字符串，选填，执业领域
    - practice_years：整数，选填，执业年限
    - firm_name：字符串，选填，律所名称
    - introduction：字符串，选填，个人简介
    """
    data = request.get_json()

    # 1. 获取当前登录用户信息
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    # 2. 查询目标律师记录
    lawyer_profile = LawyerProfile.query.get(lawyer_id)
    if not lawyer_profile:
        return Result.error(msg='该律师信息不存在', code=400)

    # 3. 权限校验
    # 普通用户无权限
    if current_user.role == 'user':
        return Result.error(msg='无权限修改律师信息', code=403)

    # 律师角色仅能修改本人信息
    if current_user.role == 'lawyer' and lawyer_profile.user_id != current_user_id:
        return Result.error(msg='无权限修改其他律师信息', code=403)

    # 管理员可修改任意律师信息（role == 'admin'时直接放行）

    # 4. 参数合法性校验与更新
    try:
        # 真实姓名
        real_name = data.get('real_name')
        if real_name is not None:
            real_name = str(real_name).strip()
            if len(real_name) > 50:
                return Result.error(msg='真实姓名长度不能超过50个字符', code=400)
            lawyer_profile.real_name = real_name

        # 执业证号
        license_number = data.get('license_number')
        if license_number is not None:
            license_number = str(license_number).strip()
            if len(license_number) > 50:
                return Result.error(msg='执业证号长度不能超过50个字符', code=400)
            lawyer_profile.license_number = license_number

        # 执业领域
        practice_field = data.get('practice_field')
        if practice_field is not None:
            practice_field = str(practice_field).strip()
            if len(practice_field) > 100:
                return Result.error(msg='执业领域长度不能超过100个字符', code=400)
            lawyer_profile.practice_field = practice_field

        # 执业年限（必须>=0）
        practice_years = data.get('practice_years')
        if practice_years is not None:
            try:
                practice_years = int(practice_years)
                if practice_years < 0:
                    return Result.error(msg='执业年限不能为负数', code=400)
                lawyer_profile.practice_years = practice_years
            except ValueError:
                return Result.error(msg='执业年限必须为整数', code=400)

        # 律所名称
        firm_name = data.get('firm_name')
        if firm_name is not None:
            firm_name = str(firm_name).strip()
            if len(firm_name) > 100:
                return Result.error(msg='律所名称长度不能超过100个字符', code=400)
            lawyer_profile.firm_name = firm_name

        # 所在地区
        region = data.get('region')
        if region is not None:
            region = str(region).strip()
            if len(region) > 50:
                return Result.error(msg='所在地区长度不能超过50个字符', code=400)
            lawyer_profile.region = region

        # 个人简介
        introduction = data.get('introduction')
        if introduction is not None:
            introduction = str(introduction).strip()
            lawyer_profile.introduction = introduction

        # 评分（仅管理员可修改）
        if current_user.role == 'admin':
            rating = data.get('rating')
            if rating is not None:
                try:
                    rating = float(rating)
                    if rating < 0 or rating > 5:
                        return Result.error(msg='评分必须在0-5之间', code=400)
                    lawyer_profile.rating = rating
                except ValueError:
                    return Result.error(msg='评分格式不正确', code=400)

            # 办结案件数（仅管理员可修改）
            case_count = data.get('case_count')
            if case_count is not None:
                try:
                    case_count = int(case_count)
                    if case_count < 0:
                        return Result.error(msg='办结案件数不能为负数', code=400)
                    lawyer_profile.case_count = case_count
                except ValueError:
                    return Result.error(msg='办结案件数必须为整数', code=400)

            # 联系电话（仅管理员可修改用户表）
            phone = data.get('phone')
            if phone is not None:
                user = User.query.get(lawyer_profile.user_id)
                if user:
                    user.phone = str(phone).strip()

            # 电子邮箱（仅管理员可修改用户表）
            email = data.get('email')
            if email is not None:
                user = User.query.get(lawyer_profile.user_id)
                if user:
                    user.email = str(email).strip()

        # 5. 提交数据库事务
        db.session.commit()

        # 6. 返回更新后的完整律师详情信息
        user = User.query.get(lawyer_profile.user_id)
        detail = {
            'user_id': user.id,
            'username': user.username,
            'avatar': user.avatar,
            'phone': user.phone,
            'email': user.email,
            'id': lawyer_profile.id,
            'real_name': lawyer_profile.real_name,
            'license_number': lawyer_profile.license_number,
            'practice_field': lawyer_profile.practice_field,
            'practice_years': lawyer_profile.practice_years,
            'firm_name': lawyer_profile.firm_name,
            'region': lawyer_profile.region,
            'introduction': lawyer_profile.introduction,
            'rating': lawyer_profile.rating,
            'case_count': lawyer_profile.case_count,
            'create_time': lawyer_profile.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }

        return Result.success(data=detail, msg='修改成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='修改失败，请稍后重试', code=500)


# ==================== 接口5：律师删除（管理员专属） ====================
@lawyer_bp.route('/delete/<int:lawyer_id>', methods=['DELETE'])
@jwt_required()
def delete_lawyer(lawyer_id):
    """
    律师删除接口
    请求方式：DELETE
    请求路径：/api/lawyer/delete/<int:lawyer_id>
    访问权限：仅admin管理员可调用
    """
    # 1. 获取当前登录用户信息
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    # 2. 权限校验：仅管理员可删除
    if current_user.role != 'admin':
        return Result.error(msg='无权限删除律师档案', code=403)

    # 3. 查询目标律师记录
    lawyer_profile = LawyerProfile.query.get(lawyer_id)
    if not lawyer_profile:
        return Result.error(msg='该律师信息不存在', code=400)

    # 4. 获取关联的用户ID
    user_id = lawyer_profile.user_id

    try:
        # 5. 删除律师档案（级联删除用户表数据）
        # 由于User表设置了cascade='all, delete-orphan'，删除用户会自动删除关联的律师档案
        user = User.query.get(user_id)
        if user:
            db.session.delete(user)
        else:
            db.session.delete(lawyer_profile)

        db.session.commit()
        return Result.success(msg='删除成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='删除失败：' + str(e), code=500)


# ==================== 接口6：律师今日咨询统计 ====================
@lawyer_bp.route('/stats/chat/<int:lawyer_id>', methods=['GET'])
@jwt_required()
def get_lawyer_today_chat_stats(lawyer_id):
    """
    律师今日咨询统计接口
    请求方式：GET
    请求路径：/api/lawyer/stats/chat/<int:lawyer_id>
    访问权限：登录用户可访问
    返回：当日该律师的咨询会话总数
    """
    # 1. 查询律师是否存在
    lawyer_profile = LawyerProfile.query.get(lawyer_id)
    if not lawyer_profile:
        return Result.error(msg='该律师信息不存在', code=400)

    # 2. 获取今日日期范围
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    # 3. 统计今日咨询会话数（以律师user_id关联）
    count = db.session.query(ConsultSession).filter(
        ConsultSession.lawyer_id == lawyer_profile.user_id,
        ConsultSession.create_time >= today_start,
        ConsultSession.create_time <= today_end
    ).count()

    return Result.success(data={'count': count}, msg='获取成功')


# ==================== 接口7：律师今日受托统计 ====================
@lawyer_bp.route('/stats/trust/<int:lawyer_id>', methods=['GET'])
@jwt_required()
def get_lawyer_today_trust_stats(lawyer_id):
    """
    律师今日受托统计接口
    请求方式：GET
    请求路径：/api/lawyer/stats/trust/<int:lawyer_id>
    访问权限：登录用户可访问
    返回：当日该律师已接受的委托案件总数
    """
    # 1. 查询律师是否存在
    lawyer_profile = LawyerProfile.query.get(lawyer_id)
    if not lawyer_profile:
        return Result.error(msg='该律师信息不存在', code=400)

    # 2. 获取今日日期范围
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    # 3. 统计今日已接受的委托数（accepted/processing/completed状态都算）
    count = db.session.query(CaseEntrust).filter(
        CaseEntrust.lawyer_id == lawyer_profile.user_id,
        CaseEntrust.status.in_(['accepted', 'processing', 'completed']),
        CaseEntrust.update_time >= today_start,
        CaseEntrust.update_time <= today_end
    ).count()

    return Result.success(data={'count': count}, msg='获取成功')


# ==================== 接口8：律师待审核委托未读状态查询 ====================
@lawyer_bp.route('/stats/unread-trust', methods=['GET'])
@jwt_required()
def get_lawyer_unread_trust_stats():
    """
    律师待审核委托未读状态查询接口
    请求方式：GET
    请求路径：/api/lawyer/stats/unread-trust
    访问权限：登录律师可访问
    返回：hasUnread（布尔值），true=存在未查看新委托
    """
    # 1. 获取当前登录用户信息
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    # 2. 权限校验：仅律师可查询
    if current_user.role != 'lawyer':
        return Result.error(msg='无权限查询委托未读状态', code=403)

    # 3. 查询是否存在未读的待审核委托
    unread_count = db.session.query(CaseEntrust).filter(
        CaseEntrust.lawyer_id == current_user_id,
        CaseEntrust.status == 'pending',
        CaseEntrust.is_lawyer_read == False
    ).count()

    has_unread = unread_count > 0

    return Result.success(data={'hasUnread': has_unread}, msg='获取成功')


# ==================== 接口9：律师委托已读标记 ====================
@lawyer_bp.route('/trust/read', methods=['PUT'])
@jwt_required()
def mark_lawyer_trust_read():
    """
    律师委托已读标记接口
    请求方式：PUT
    请求路径：/api/lawyer/trust/read
    访问权限：登录律师可访问
    业务逻辑：批量更新该律师全部待审核委托的查看状态为已读
    """
    # 1. 获取当前登录用户信息
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    # 2. 权限校验：仅律师可操作
    if current_user.role != 'lawyer':
        return Result.error(msg='无权限标记委托已读', code=403)

    try:
        # 3. 批量更新该律师全部待审核委托的is_lawyer_read为true
        db.session.query(CaseEntrust).filter(
            CaseEntrust.lawyer_id == current_user_id,
            CaseEntrust.status == 'pending'
        ).update({'is_lawyer_read': True}, synchronize_session=False)

        db.session.commit()

        return Result.success(msg='标记已读成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='标记已读失败：' + str(e), code=500)