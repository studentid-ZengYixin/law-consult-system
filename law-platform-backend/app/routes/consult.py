"""
咨询模块路由文件
包含创建咨询会话、发送咨询消息、获取消息列表、获取会话列表、结束会话等接口
"""
import os
import uuid
from datetime import datetime
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from sqlalchemy import func
from app import db
from app.models import User, LawyerProfile, ConsultSession, ConsultMessage
from app.utils.response import Result

# 创建咨询蓝图
consult_bp = Blueprint('consult', __name__, url_prefix='/api/consult')

# 允许的图片格式
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
# 图片最大大小（5MB）
MAX_IMAGE_SIZE = 5 * 1024 * 1024


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_path():
    """获取并确保上传目录存在"""
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'uploads', 'consult')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    return upload_dir


def save_upload_image(file):
    """
    保存上传的图片文件
    返回相对路径，失败返回None
    """
    if not file or file.filename == '':
        return None

    # 检查文件格式
    if not allowed_file(file.filename):
        return None

    # 检查文件大小
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)  # Reset to beginning
    if size > MAX_IMAGE_SIZE:
        return None

    # 生成UUID文件名
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"

    # 按年月分目录
    now = datetime.now()
    sub_dir = os.path.join(str(now.year), f"{now.month:02d}")
    save_dir = os.path.join(get_upload_path(), sub_dir)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    # 保存文件
    filepath = os.path.join(save_dir, filename)
    file.save(filepath)

    # 返回相对路径
    return os.path.join('consult', sub_dir, filename).replace('\\', '/')


# ==================== 接口1：创建咨询会话 ====================
@consult_bp.route('/session/create', methods=['POST'])
@jwt_required()
def create_session():
    """
    创建咨询会话接口
    请求方式：POST
    请求路径：/api/consult/session/create
    访问权限：登录用户（仅普通用户可发起，律师角色不可主动发起）

    请求参数（JSON Body）：
    - lawyer_id：整数，必填，目标律师的用户ID
    """
    data = request.get_json()

    # 获取当前用户ID
    current_user_id = int(get_jwt_identity())

    # 1. 校验当前登录用户角色：普通用户可发起，管理员可查看
    current_user = User.query.get(current_user_id)
    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    if current_user.role not in ['user', 'admin']:
        return Result.error(msg='仅普通用户和管理员可发起咨询', code=403)

    # 2. 获取律师ID并校验律师是否存在
    lawyer_id = data.get('lawyer_id')
    if not lawyer_id:
        return Result.error(msg='请指定要咨询的律师', code=400)

    try:
        lawyer_id = int(lawyer_id)
    except ValueError:
        return Result.error(msg='律师ID参数非法', code=400)

    # 校验律师是否存在且角色为lawyer
    lawyer_user = User.query.filter_by(id=lawyer_id, role='lawyer').first()
    if not lawyer_user:
        return Result.error(msg='该律师不存在', code=400)

    # 3. 去重查询：检查是否已存在进行中的会话
    existing_session = ConsultSession.query.filter_by(
        user_id=current_user_id,
        lawyer_id=lawyer_id,
        status='ongoing'
    ).first()

    if existing_session:
        # 复用现有会话
        lawyer_profile = LawyerProfile.query.filter_by(user_id=lawyer_id).first()
        return Result.success(data={
            'session_id': existing_session.id,
            'status': existing_session.status,
            'lawyer': {
                'user_id': lawyer_user.id,
                'username': lawyer_user.username,
                'avatar': lawyer_user.avatar,
                'real_name': lawyer_profile.real_name if lawyer_profile else lawyer_user.username,
                'practice_field': lawyer_profile.practice_field if lawyer_profile else ''
            }
        }, msg='获取成功')

    # 4. 创建新会话
    try:
        new_session = ConsultSession(
            user_id=current_user_id,
            lawyer_id=lawyer_id,
            status='ongoing',
            last_msg_time=datetime.now()
        )
        db.session.add(new_session)
        db.session.commit()

        # 5. 返回会话信息
        lawyer_profile = LawyerProfile.query.filter_by(user_id=lawyer_id).first()
        return Result.success(data={
            'session_id': new_session.id,
            'status': new_session.status,
            'lawyer': {
                'user_id': lawyer_user.id,
                'username': lawyer_user.username,
                'avatar': lawyer_user.avatar,
                'real_name': lawyer_profile.real_name if lawyer_profile else lawyer_user.username,
                'practice_field': lawyer_profile.practice_field if lawyer_profile else ''
            }
        }, msg='会话创建成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='会话创建失败，请稍后重试', code=500)


# ==================== 接口2：发送咨询消息 ====================
@consult_bp.route('/message/send', methods=['POST'])
@jwt_required()
def send_message():
    """
    发送咨询消息接口
    请求方式：POST
    请求路径：/api/consult/message/send
    访问权限：登录用户（会话双方均可发送）
    请求格式：multipart/form-data（支持文本+图片同时上传）

    请求参数：
    - session_id：整数，必填，会话ID
    - content：字符串，选填，文本消息内容
    - image：文件，选填，图片文件
    """
    current_user_id = int(get_jwt_identity())

    # 1. 获取session_id并校验会话存在
    session_id = request.form.get('session_id')
    if not session_id:
        return Result.error(msg='会话ID不能为空', code=400)

    try:
        session_id = int(session_id)
    except ValueError:
        return Result.error(msg='会话ID参数非法', code=400)

    session = ConsultSession.query.get(session_id)
    if not session:
        return Result.error(msg='会话不存在', code=400)

    # 2. 权限校验：当前用户必须是会话成员
    if current_user_id != session.user_id and current_user_id != session.lawyer_id:
        return Result.error(msg='无权限操作该会话', code=403)

    # 3. 校验会话状态
    if session.status == 'closed':
        return Result.error(msg='会话已结束，无法发送消息', code=400)

    # 4. 获取消息内容
    content = request.form.get('content', '').strip()

    # 5. 处理图片上传
    image_url = None
    if 'image' in request.files:
        image_file = request.files['image']
        if image_file.filename:
            image_url = save_upload_image(image_file)
            if image_url is None:
                return Result.error(msg='图片上传失败，请检查文件格式（仅支持jpg、jpeg、png、gif）和大小（最大5MB）', code=400)

    # 6. 内容校验：文本和图片不能同时为空
    if not content and not image_url:
        return Result.error(msg='消息内容不能为空', code=400)

    # 7. 自动判定发送方类型
    current_user = User.query.get(current_user_id)
    if current_user.role == 'user':
        sender_type = 'user'
    elif current_user.role == 'lawyer':
        sender_type = 'lawyer'
    elif current_user.role == 'admin':
        # 管理员发送消息，根据会话判断以哪一方身份发送
        # 管理员作为监督者，默认以user身份发送
        sender_type = 'user'
    else:
        return Result.error(msg='无效的用户角色', code=400)

    # 8. 创建消息记录
    try:
        message = ConsultMessage(
            session_id=session_id,
            sender_type=sender_type,
            sender_id=current_user_id,
            content=content if content else None,
            image_url=image_url,
            is_read=False
        )
        db.session.add(message)

        # 9. 同步更新会话表
        if content:
            session.last_message = content[:50] if len(content) > 50 else content
        else:
            session.last_message = '[图片]'
        session.last_msg_time = datetime.now()

        db.session.commit()

        # 10. 返回完整的消息记录
        return Result.success(data={
            'id': message.id,
            'session_id': message.session_id,
            'sender_type': message.sender_type,
            'sender_id': message.sender_id,
            'content': message.content,
            'image_url': message.image_url,
            'is_read': message.is_read,
            'create_time': message.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }, msg='发送成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='消息发送失败，请稍后重试', code=500)


# ==================== 接口3：获取会话消息列表 ====================
@consult_bp.route('/message/list', methods=['GET'])
@jwt_required()
def get_message_list():
    """
    获取会话消息列表接口
    请求方式：GET
    请求路径：/api/consult/message/list
    访问权限：登录用户（会话双方均可查看）

    请求参数（Query）：
    - session_id：整数，必填，会话ID
    - page：整数，选填，默认1，页码
    - page_size：整数，选填，默认20，每页条数
    """
    current_user_id = int(get_jwt_identity())

    # 1. 参数获取与校验
    session_id = request.args.get('session_id')
    if not session_id:
        return Result.error(msg='会话ID不能为空', code=400)

    try:
        session_id = int(session_id)
    except ValueError:
        return Result.error(msg='会话ID参数非法', code=400)

    # 分页参数
    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    try:
        page_size = int(request.args.get('page_size', 20))
        if page_size < 1:
            page_size = 20
        if page_size > 100:
            page_size = 100
    except ValueError:
        page_size = 20

    # 2. 校验会话存在性和访问权限
    session = ConsultSession.query.get(session_id)
    if not session:
        return Result.error(msg='会话不存在', code=400)

    # 所有角色都必须是会话双方之一才能查看
    if current_user_id != session.user_id and current_user_id != session.lawyer_id:
        return Result.error(msg='无权限查看该会话消息', code=403)

    # 3. 查询消息列表，按create_time正序
    query = ConsultMessage.query.filter_by(session_id=session_id).order_by(ConsultMessage.create_time.asc())
    total = query.count()
    offset = (page - 1) * page_size
    messages = query.offset(offset).limit(page_size).all()

    # 4. 自动标记已读：将对方发送的未读消息批量更新为已读
    try:
        # 确定对方角色
        if current_user_id == session.user_id:
            other_sender_type = 'lawyer'
        else:
            other_sender_type = 'user'

        # 批量更新未读消息
        ConsultMessage.query.filter(
            ConsultMessage.session_id == session_id,
            ConsultMessage.sender_type == other_sender_type,
            ConsultMessage.is_read == False
        ).update({'is_read': True})
        db.session.commit()
    except Exception:
        db.session.rollback()

    # 5. 整理返回数据
    message_list = [{
        'id': msg.id,
        'session_id': msg.session_id,
        'sender_type': msg.sender_type,
        'sender_id': msg.sender_id,
        'content': msg.content,
        'image_url': msg.image_url,
        'is_read': msg.is_read,
        'create_time': msg.create_time.strftime('%Y-%m-%d %H:%M:%S')
    } for msg in messages]

    return Result.page_success(
        data_list=message_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口4：获取我的会话列表 ====================
@consult_bp.route('/session/list', methods=['GET'])
@jwt_required()
def get_session_list():
    """
    获取我的会话列表接口
    请求方式：GET
    请求路径：/api/consult/session/list
    访问权限：登录用户（所有角色）

    请求参数（Query）：
    - page：整数，选填，默认1
    - page_size：整数，选填，默认10
    """
    current_user_id = int(get_jwt_identity())

    # 分页参数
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

    # 1. 根据当前用户角色筛选会话 - 所有角色都只能查看自己参与的会话
    current_user = User.query.get(current_user_id)
    if current_user.role == 'user':
        query = ConsultSession.query.filter_by(user_id=current_user_id)
    elif current_user.role == 'lawyer':
        query = ConsultSession.query.filter_by(lawyer_id=current_user_id)
    else:
        # 管理员也只能查看自己参与的会话（作为user_id或lawyer_id）
        query = ConsultSession.query.filter(
            (ConsultSession.user_id == current_user_id) | (ConsultSession.lawyer_id == current_user_id)
        )

    # 按last_msg_time降序排列（MySQL兼容写法）
    query = query.order_by(db.case(
        (ConsultSession.last_msg_time == None, 1),
        else_=0
    ).asc(), ConsultSession.last_msg_time.desc())

    # 统计总数
    total = query.count()
    offset = (page - 1) * page_size
    sessions = query.offset(offset).limit(page_size).all()

    # 2. 批量预取关联数据，避免 N+1 查询
    other_user_ids = [
        session.lawyer_id if current_user_id == session.user_id else session.user_id
        for session in sessions
    ]
    other_users = {u.id: u for u in User.query.filter(User.id.in_(other_user_ids)).all()}
    other_profiles = {
        p.user_id: p for p in LawyerProfile.query.filter(LawyerProfile.user_id.in_(other_user_ids)).all()
    }

    # 未读数：一次 GROUP BY 查本页所有会话（按 session_id + sender_type 分组）
    session_ids = [s.id for s in sessions]
    unread_rows = db.session.query(
        ConsultMessage.session_id,
        ConsultMessage.sender_type,
        func.count(ConsultMessage.id)
    ).filter(
        ConsultMessage.session_id.in_(session_ids),
        ConsultMessage.is_read == False
    ).group_by(ConsultMessage.session_id, ConsultMessage.sender_type).all()
    unread_map = {(sid, stype): cnt for sid, stype, cnt in unread_rows}

    session_list = []
    for session in sessions:
        # 确定对方用户ID与消息发送方类型
        if current_user_id == session.user_id:
            other_user_id = session.lawyer_id
            other_sender_type = 'lawyer'
        else:
            other_user_id = session.user_id
            other_sender_type = 'user'

        other_user = other_users.get(other_user_id)
        other_profile = other_profiles.get(other_user_id)
        unread_count = unread_map.get((session.id, other_sender_type), 0)

        session_list.append({
            'session_id': session.id,
            'other_user': {
                'user_id': other_user.id if other_user else other_user_id,
                'username': other_user.username if other_user else '',
                'avatar': other_user.avatar if other_user else '',
                'role': other_user.role if other_user else '',
                'real_name': other_profile.real_name if other_profile else (other_user.username if other_user else ''),
                'practice_field': other_profile.practice_field if other_profile else ''
            },
            'status': session.status,
            'last_message': session.last_message,
            'last_msg_time': session.last_msg_time.strftime('%Y-%m-%d %H:%M:%S') if session.last_msg_time else None,
            'unread_count': unread_count,
            'create_time': session.create_time.strftime('%Y-%m-%d %H:%M:%S')
        })

    return Result.page_success(
        data_list=session_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 管理员专属：查看全平台会话列表 ====================
@consult_bp.route('/admin/session/list', methods=['GET'])
@jwt_required()
def admin_get_all_sessions():
    """
    管理员查看全平台所有咨询会话接口
    请求方式：GET
    请求路径：/api/consult/admin/session/list
    访问权限：管理员

    请求参数（Query）：
    - page：整数，选填，默认1
    - page_size：整数，选填，默认10
    """
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if current_user.role != 'admin':
        return Result.error(msg='无权限访问', code=403)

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

    query = ConsultSession.query.order_by(db.case(
        (ConsultSession.last_msg_time == None, 1),
        else_=0
    ).asc(), ConsultSession.last_msg_time.desc())

    total = query.count()
    offset = (page - 1) * page_size
    sessions = query.offset(offset).limit(page_size).all()

    # 批量预取用户/律师资料/消息数，避免 N+1 查询
    user_ids = []
    for session in sessions:
        user_ids.append(session.user_id)
        user_ids.append(session.lawyer_id)
    users = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()}
    profiles = {p.user_id: p for p in LawyerProfile.query.filter(LawyerProfile.user_id.in_(user_ids)).all()}

    session_ids = [s.id for s in sessions]
    msg_rows = db.session.query(
        ConsultMessage.session_id, func.count(ConsultMessage.id)
    ).filter(
        ConsultMessage.session_id.in_(session_ids)
    ).group_by(ConsultMessage.session_id).all()
    msg_map = dict(msg_rows)

    session_list = []
    for session in sessions:
        user_info = users.get(session.user_id)
        lawyer_info = users.get(session.lawyer_id)

        user_profile = profiles.get(session.user_id)
        lawyer_profile = profiles.get(session.lawyer_id)

        msg_count = msg_map.get(session.id, 0)

        session_list.append({
            'session_id': session.id,
            'user': {
                'user_id': user_info.id if user_info else '',
                'username': user_info.username if user_info else '',
                'avatar': user_info.avatar if user_info else '',
                'real_name': user_profile.real_name if user_profile else (user_info.username if user_info else '')
            },
            'lawyer': {
                'user_id': lawyer_info.id if lawyer_info else '',
                'username': lawyer_info.username if lawyer_info else '',
                'avatar': lawyer_info.avatar if lawyer_info else '',
                'real_name': lawyer_profile.real_name if lawyer_profile else (lawyer_info.username if lawyer_info else ''),
                'practice_field': lawyer_profile.practice_field if lawyer_profile else ''
            },
            'status': session.status,
            'last_message': session.last_message,
            'last_msg_time': session.last_msg_time.strftime('%Y-%m-%d %H:%M:%S') if session.last_msg_time else None,
            'msg_count': msg_count,
            'create_time': session.create_time.strftime('%Y-%m-%d %H:%M:%S')
        })

    return Result.page_success(
        data_list=session_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 管理员专属：查看任意会话消息 ====================
@consult_bp.route('/admin/message/list', methods=['GET'])
@jwt_required()
def admin_get_session_messages():
    """
    管理员查看任意会话消息接口
    请求方式：GET
    请求路径：/api/consult/admin/message/list
    访问权限：管理员

    请求参数（Query）：
    - session_id：整数，必填，会话ID
    - page：整数，选填，默认1
    - page_size：整数，选填，默认20
    """
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)

    if current_user.role != 'admin':
        return Result.error(msg='无权限访问', code=403)

    session_id = request.args.get('session_id')
    if not session_id:
        return Result.error(msg='会话ID不能为空', code=400)

    try:
        session_id = int(session_id)
    except ValueError:
        return Result.error(msg='会话ID参数非法', code=400)

    session = ConsultSession.query.get(session_id)
    if not session:
        return Result.error(msg='会话不存在', code=400)

    try:
        page = int(request.args.get('page', 1))
        if page < 1:
            page = 1
    except ValueError:
        page = 1

    try:
        page_size = int(request.args.get('page_size', 20))
        if page_size < 1:
            page_size = 20
        if page_size > 100:
            page_size = 100
    except ValueError:
        page_size = 20

    query = ConsultMessage.query.filter_by(session_id=session_id).order_by(ConsultMessage.create_time.asc())
    total = query.count()
    offset = (page - 1) * page_size
    messages = query.offset(offset).limit(page_size).all()

    user_info = User.query.get(session.user_id)
    lawyer_info = User.query.get(session.lawyer_id)

    user_profile = LawyerProfile.query.filter_by(user_id=session.user_id).first()
    lawyer_profile = LawyerProfile.query.filter_by(user_id=session.lawyer_id).first()

    message_list = []
    for msg in messages:
        sender_info = None
        if msg.sender_type == 'user':
            sender_info = {
                'user_id': user_info.id if user_info else '',
                'username': user_info.username if user_info else '',
                'avatar': user_info.avatar if user_info else '',
                'real_name': user_profile.real_name if user_profile else (user_info.username if user_info else '')
            }
        else:
            sender_info = {
                'user_id': lawyer_info.id if lawyer_info else '',
                'username': lawyer_info.username if lawyer_info else '',
                'avatar': lawyer_info.avatar if lawyer_info else '',
                'real_name': lawyer_profile.real_name if lawyer_profile else (lawyer_info.username if lawyer_info else '')
            }

        message_list.append({
            'id': msg.id,
            'session_id': msg.session_id,
            'sender_type': msg.sender_type,
            'sender_id': msg.sender_id,
            'sender_info': sender_info,
            'content': msg.content,
            'image_url': msg.image_url,
            'is_read': msg.is_read,
            'create_time': msg.create_time.strftime('%Y-%m-%d %H:%M:%S')
        })

    return Result.page_success(
        data_list=message_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口5：结束咨询会话 ====================
@consult_bp.route('/session/close/<int:session_id>', methods=['PUT'])
@jwt_required()
def close_session(session_id):
    """
    结束咨询会话接口
    请求方式：PUT
    请求路径：/api/consult/session/close/<int:session_id>
    访问权限：登录用户（会话双方均可结束）

    路径参数：session_id 会话ID
    """
    current_user_id = int(get_jwt_identity())

    # 1. 校验会话存在性
    session = ConsultSession.query.get(session_id)
    if not session:
        return Result.error(msg='会话不存在', code=400)

    # 2. 校验访问权限
    if current_user_id != session.user_id and current_user_id != session.lawyer_id:
        return Result.error(msg='无权限操作该会话', code=403)

    # 3. 校验会话状态
    if session.status == 'closed':
        return Result.success(msg='会话已结束，无需重复操作')

    # 4. 更新会话状态
    try:
        session.status = 'closed'
        db.session.commit()
        return Result.success(msg='会话已结束')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='操作失败，请稍后重试', code=500)
