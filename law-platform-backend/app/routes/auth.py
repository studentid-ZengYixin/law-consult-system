"""
认证模块路由文件
包含用户注册、登录、获取用户信息、修改个人信息、修改密码等接口
"""
import re
from flask import Blueprint, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models import User
from app.utils.rate_limit import rate_limit, client_ip
from app.utils.response import Result

# 创建认证蓝图
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def _login_key(request):
    """登录限流键：IP + 用户名，防止单账号被撞库，同时限制单 IP 喷洒"""
    payload = request.get_json(silent=True) or {}
    username = str(payload.get('username', '')).strip().lower()
    return f'{client_ip(request)}:{username}'


# ==================== 接口1：用户注册 ====================
@auth_bp.route('/register', methods=['POST'])
@rate_limit('register', limit=5, window=3600)
def register():
    """
    用户注册接口（仅开放普通用户注册）
    请求方式：POST
    请求路径：/api/auth/register
    访问权限：匿名访问

    请求参数（JSON Body）：
    - username：字符串，必填，长度3-20位，用户名
    - password：字符串，必填，长度6-20位，密码
    - phone：字符串，必填，手机号
    - email：字符串，必填，邮箱

    安全说明：注册角色固定为 user，管理员/律师由后台或初始化脚本创建，
    防止通过注册接口提交 role=admin 越权提权。
    """
    data = request.get_json()

    # 获取参数
    username = data.get('username', '').strip()
    password = data.get('password', '')
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()

    # 1. 参数校验
    # 用户名校验
    if not username:
        return Result.error(msg='用户名不能为空', code=400)
    if len(username) < 3 or len(username) > 20:
        return Result.error(msg='用户名长度需在3-20位之间', code=400)

    # 密码校验
    if not password:
        return Result.error(msg='密码不能为空', code=400)
    if len(password) < 6 or len(password) > 20:
        return Result.error(msg='密码长度需在6-20位之间', code=400)

    # 手机号格式校验（必填）
    if not phone:
        return Result.error(msg='手机号不能为空', code=400)
    if not re.match(r'^1[3-9]\d{9}$', phone):
        return Result.error(msg='手机号格式不正确', code=400)

    # 邮箱格式校验（必填）
    if not email:
        return Result.error(msg='邮箱不能为空', code=400)
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return Result.error(msg='邮箱格式不正确', code=400)

    # 2. 用户名唯一性校验
    if User.query.filter_by(username=username).first():
        return Result.error(msg='该用户名已被注册', code=400)

    # 3. 创建用户（注册角色固定为普通用户）
    try:
        user = User(
            username=username,
            role='user',
            phone=phone,
            email=email,
            is_audit=1
        )
        # 使用bcrypt加密密码
        user.set_password(password)
        db.session.add(user)

        # 4. 提交事务
        db.session.commit()

        # 返回用户基本信息（不含密码）
        return Result.success(data={
            'id': user.id,
            'username': user.username,
            'role': user.role,
            'phone': user.phone,
            'email': user.email,
            'avatar': user.avatar
        }, msg='注册成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='注册失败，请稍后重试', code=500)


# ==================== 接口2：用户登录 ====================
@auth_bp.route('/login', methods=['POST'])
@rate_limit('login_ip', limit=30, window=300)          # 单 IP 5 分钟最多 30 次
@rate_limit('login_account', limit=10, window=300, key_func=_login_key)  # 单账号 5 分钟最多 10 次
def login():
    """
    用户登录接口
    请求方式：POST
    请求路径：/api/auth/login
    访问权限：匿名访问

    请求参数（JSON Body）：
    - username：字符串，必填
    - password：字符串，必填
    - role：字符串，必填，用户选择的登录身份（user/lawyer/admin）
    """
    data = request.get_json()

    # 获取参数
    username = data.get('username', '').strip()
    password = data.get('password', '')
    role = data.get('role', '').strip()

    # 1. 参数校验
    if not username:
        return Result.error(msg='用户名不能为空', code=400)
    if not password:
        return Result.error(msg='密码不能为空', code=400)
    if not role or role not in ['user', 'lawyer', 'admin']:
        return Result.error(msg='请选择正确的登录身份', code=400)

    # 2. 查询用户
    user = User.query.filter_by(username=username).first()
    if not user:
        return Result.error(msg='用户不存在', code=400)

    # 3. 校验密码
    if not user.check_password(password):
        return Result.error(msg='密码错误', code=400)

    # 4. 校验角色匹配
    if user.role != role:
        return Result.error(msg='登录身份与账号类型不匹配', code=400)

    # 5. 管理员账号需校验审核状态
    if user.role == 'admin' and user.is_audit != 1:
        return Result.error(msg='管理员账号待审核，请联系平台管理员开通', code=400)

    # 6. 生成JWT，添加claims
    additional_claims = {
        'user_id': user.id,
        'username': user.username,
        'role': user.role
    }
    # Flask-JWT-Extended要求identity必须是字符串
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)

    # 7. 返回token和用户信息
    return Result.success(data={
        'access_token': access_token,
        'user_info': {
            'id': user.id,
            'username': user.username,
            'role': user.role,
            'phone': user.phone,
            'avatar': user.avatar,
            'is_audit': user.is_audit,
            'create_time': user.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }
    }, msg='登录成功')


# ==================== 接口3：获取当前用户信息 ====================
@auth_bp.route('/info', methods=['GET'])
@jwt_required()
def get_user_info():
    """
    获取当前用户信息接口
    请求方式：GET
    请求路径：/api/auth/info
    访问权限：登录用户（所有角色）
    """
    # 获取当前用户ID（JWT中存储的是字符串，转为整数）
    current_user_id = int(get_jwt_identity())

    # 查询用户详情
    user = User.query.get(current_user_id)
    if not user:
        return Result.error(msg='用户不存在', code=400)

    # 构建返回数据
    user_info = {
        'id': user.id,
        'username': user.username,
        'role': user.role,
        'phone': user.phone,
        'email': user.email,
        'avatar': user.avatar,
        'create_time': user.create_time.strftime('%Y-%m-%d %H:%M:%S')
    }

    # 律师角色额外返回律师详情
    if user.role == 'lawyer' and user.lawyer_profile:
        user_info['lawyer_info'] = {
            'real_name': user.lawyer_profile.real_name,
            'license_number': user.lawyer_profile.license_number,
            'practice_field': user.lawyer_profile.practice_field,
            'practice_years': user.lawyer_profile.practice_years,
            'firm_name': user.lawyer_profile.firm_name,
            'introduction': user.lawyer_profile.introduction,
            'rating': user.lawyer_profile.rating,
            'case_count': user.lawyer_profile.case_count
        }

    return Result.success(data=user_info, msg='获取成功')


# ==================== 接口4：修改个人信息 ====================
@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """
    修改个人信息接口
    请求方式：PUT
    请求路径：/api/auth/profile
    访问权限：登录用户（所有角色）

    请求参数（JSON Body）：
    - username：字符串，选填，用户名
    - phone：字符串，选填，手机号
    - email：字符串，选填，邮箱
    - avatar：字符串，选填，头像地址
    - 律师角色额外可修改：real_name、practice_field、firm_name、introduction
    """
    data = request.get_json()

    # 获取当前用户ID（JWT中存储的是字符串，转为整数）
    current_user_id = int(get_jwt_identity())

    # 查询用户
    user = User.query.get(current_user_id)
    if not user:
        return Result.error(msg='用户不存在', code=400)

    # 用户名校验（选填但有值时校验）
    username = data.get('username', '').strip()
    if username:
        if len(username) < 3 or len(username) > 20:
            return Result.error(msg='用户名长度需在3-20位之间', code=400)
        # 检查用户名是否已被其他用户使用
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != current_user_id:
            return Result.error(msg='该用户名已被注册', code=400)
        user.username = username

    # 手机号格式校验（选填但有值时校验）
    phone = data.get('phone', '').strip()
    if phone:
        if not re.match(r'^1[3-9]\d{9}$', phone):
            return Result.error(msg='手机号格式不正确', code=400)
        user.phone = phone

    # 邮箱格式校验（选填但有值时校验）
    email = data.get('email', '').strip()
    if email:
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return Result.error(msg='邮箱格式不正确', code=400)
        user.email = email

    # 头像地址
    avatar = data.get('avatar')
    if avatar is not None:
        user.avatar = avatar.strip() if isinstance(avatar, str) else avatar

    # 律师角色额外更新律师详情
    if user.role == 'lawyer' and user.lawyer_profile:
        lawyer_profile = user.lawyer_profile

        real_name = data.get('real_name', '').strip()
        if real_name:
            lawyer_profile.real_name = real_name

        practice_field = data.get('practice_field', '').strip()
        if practice_field:
            lawyer_profile.practice_field = practice_field

        firm_name = data.get('firm_name')
        if firm_name is not None:
            lawyer_profile.firm_name = firm_name.strip() if isinstance(firm_name, str) else firm_name

        introduction = data.get('introduction')
        if introduction is not None:
            lawyer_profile.introduction = introduction.strip() if isinstance(introduction, str) else introduction

    try:
        db.session.commit()

        # 重新构建返回数据
        user_info = {
            'id': user.id,
            'username': user.username,
            'role': user.role,
            'phone': user.phone,
            'email': user.email,
            'avatar': user.avatar,
            'create_time': user.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }

        # 律师角色额外返回律师详情
        if user.role == 'lawyer' and user.lawyer_profile:
            user_info['lawyer_info'] = {
                'real_name': user.lawyer_profile.real_name,
                'license_number': user.lawyer_profile.license_number,
                'practice_field': user.lawyer_profile.practice_field,
                'practice_years': user.lawyer_profile.practice_years,
                'firm_name': user.lawyer_profile.firm_name,
                'introduction': user.lawyer_profile.introduction,
                'rating': user.lawyer_profile.rating,
                'case_count': user.lawyer_profile.case_count
            }

        return Result.success(data=user_info, msg='修改成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='修改失败，请稍后重试', code=500)


# ==================== 接口5：修改密码 ====================
@auth_bp.route('/password', methods=['PUT'])
@jwt_required()
def change_password():
    """
    修改密码接口
    请求方式：PUT
    请求路径：/api/auth/password
    访问权限：登录用户（所有角色）

    请求参数（JSON Body）：
    - old_password：字符串，必填，原密码
    - new_password：字符串，必填，新密码，长度6-20位
    """
    data = request.get_json()

    # 获取参数
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    # 1. 参数校验
    if not old_password:
        return Result.error(msg='原密码不能为空', code=400)
    if not new_password:
        return Result.error(msg='新密码不能为空', code=400)
    if len(new_password) < 6 or len(new_password) > 20:
        return Result.error(msg='新密码长度需在6-20位之间', code=400)

    # 获取当前用户
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    if not user:
        return Result.error(msg='用户不存在', code=400)

    # 2. 校验原密码
    if not user.check_password(old_password):
        return Result.error(msg='原密码错误', code=400)

    # 3. 新密码与原密码不能相同
    if old_password == new_password:
        return Result.error(msg='新密码不能与原密码相同', code=400)

    # 4. 加密新密码并更新
    try:
        user.set_password(new_password)
        db.session.commit()
        return Result.success(msg='密码修改成功')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='密码修改失败，请稍后重试', code=500)
