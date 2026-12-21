"""
案件委托模块路由文件
包含发起委托、处理委托、更新状态、取消委托、上传合同、委托列表、委托详情等接口
"""
import os
import uuid
from datetime import datetime
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, LawyerProfile, CaseEntrust
from app.utils.response import Result

# 创建委托蓝图
contract_bp = Blueprint('contract', __name__, url_prefix='/api/contract')

# 允许的合同文件格式
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}
# 合同文件最大大小（10MB）
MAX_FILE_SIZE = 10 * 1024 * 1024


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_path():
    """获取并确保上传目录存在"""
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'uploads', 'contract')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    return upload_dir


def save_contract_file(file):
    """
    保存上传的合同文件
    返回相对路径，失败返回None
    """
    if not file or file.filename == '':
        return None, None

    # 检查文件格式
    if not allowed_file(file.filename):
        return None, '仅支持PDF、Word格式文件'

    # 检查文件大小
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)  # Reset to beginning
    if size > MAX_FILE_SIZE:
        return None, '文件大小超过10MB限制'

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

    # 返回相对路径和原始文件名
    relative_path = os.path.join('contract', sub_dir, filename).replace('\\', '/')
    return relative_path, file.filename


def validate_status_transition(current_status, new_status):
    """
    校验状态流转是否合法
    状态流转规则：pending → accepted → processing → completed / canceled
    返回 (是否合法, 错误消息)
    """
    valid_transitions = {
        'pending': ['accepted', 'canceled'],
        'accepted': ['processing', 'canceled'],
        'processing': ['completed', 'canceled'],
        'completed': [],
        'canceled': []
    }

    if current_status not in valid_transitions:
        return False, '当前状态无效'

    if new_status not in valid_transitions.get(current_status, []):
        return False, f'当前状态为{current_status}，不允许变更为{new_status}'

    return True, None


def build_entrust_detail(entrust):
    """
    构建委托详情响应数据
    关联查询委托人和律师信息
    """
    # 查询委托人信息
    user = User.query.get(entrust.user_id)
    # 查询律师信息
    lawyer = User.query.get(entrust.lawyer_id)
    lawyer_profile = LawyerProfile.query.filter_by(user_id=entrust.lawyer_id).first()

    return {
        'id': entrust.id,
        'user_id': entrust.user_id,
        'lawyer_id': entrust.lawyer_id,
        'title': entrust.title,
        'description': entrust.description,
        'status': entrust.status,
        'contract_file': entrust.contract_file,
        'amount': float(entrust.amount) if entrust.amount else None,
        'remark': entrust.remark,
        'create_time': entrust.create_time.strftime('%Y-%m-%d %H:%M:%S'),
        'update_time': entrust.update_time.strftime('%Y-%m-%d %H:%M:%S') if entrust.update_time else None,
        'user_info': {
            'user_id': user.id,
            'username': user.username,
            'avatar': user.avatar,
            'phone': user.phone
        } if user else None,
        'lawyer_info': {
            'user_id': lawyer.id,
            'username': lawyer.username,
            'avatar': lawyer.avatar,
            'phone': lawyer.phone,
            'real_name': lawyer_profile.real_name if lawyer_profile else lawyer.username,
            'practice_field': lawyer_profile.practice_field if lawyer_profile else '',
            'firm_name': lawyer_profile.firm_name if lawyer_profile else ''
        } if lawyer else None
    }


# ==================== 接口1：发起案件委托 ====================
@contract_bp.route('/create', methods=['POST'])
@jwt_required()
def create_entrust():
    """
    发起案件委托接口
    请求方式：POST
    请求路径：/api/contract/create
    访问权限：登录用户（仅普通用户可发起）

    请求参数（JSON Body）：
    - lawyer_id：整数，必填，受托律师的用户ID
    - title：字符串，必填，委托标题，长度不超过200字
    - description：字符串，选填，案件详细描述
    - amount：十进制数字，选填，委托金额，保留两位小数
    """
    data = request.get_json()
    current_user_id = int(get_jwt_identity())

    # 1. 校验当前登录用户角色必须为user
    current_user = User.query.get(current_user_id)
    if not current_user:
        return Result.error(msg='用户不存在', code=400)

    if current_user.role != 'user':
        return Result.error(msg='仅普通用户可发起委托', code=403)

    # 2. 获取参数
    lawyer_id = data.get('lawyer_id')
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    amount = data.get('amount')

    # 参数校验
    if not lawyer_id:
        return Result.error(msg='请指定受托律师', code=400)

    try:
        lawyer_id = int(lawyer_id)
    except ValueError:
        return Result.error(msg='律师ID参数非法', code=400)

    if not title:
        return Result.error(msg='委托标题不能为空', code=400)

    if len(title) > 200:
        return Result.error(msg='委托标题长度不能超过200字', code=400)

    # 3. 校验律师是否存在且角色为lawyer
    lawyer_user = User.query.filter_by(id=lawyer_id, role='lawyer').first()
    if not lawyer_user:
        return Result.error(msg='该律师不存在', code=400)

    # 4. 创建委托记录
    try:
        entrust = CaseEntrust(
            user_id=current_user_id,
            lawyer_id=lawyer_id,
            title=title,
            description=description if description else None,
            amount=amount,
            status='pending'
        )
        db.session.add(entrust)
        db.session.commit()

        return Result.success(data={
            'id': entrust.id,
            'title': entrust.title,
            'status': entrust.status,
            'amount': float(entrust.amount) if entrust.amount else None
        }, msg='委托发起成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='委托发起失败，请稍后重试', code=500)


# ==================== 接口2：律师处理委托（接受/拒绝） ====================
@contract_bp.route('/handle/<int:entrust_id>', methods=['PUT'])
@jwt_required()
def handle_entrust(entrust_id):
    """
    律师处理委托接口（接受/拒绝）
    请求方式：PUT
    请求路径：/api/contract/handle/<int:entrust_id>
    访问权限：登录用户（仅受托律师本人、管理员可操作）

    路径参数：entrust_id 委托记录ID

    请求参数（JSON Body）：
    - action：字符串，必填，枚举值 accept / reject
    - remark：字符串，选填，处理备注
    """
    data = request.get_json()
    current_user_id = int(get_jwt_identity())

    # 1. 校验委托记录是否存在
    entrust = CaseEntrust.query.get(entrust_id)
    if not entrust:
        return Result.error(msg='委托记录不存在', code=400)

    # 2. 权限校验：仅受托律师本人或管理员可操作
    current_user = User.query.get(current_user_id)
    if entrust.lawyer_id != current_user_id and current_user.role != 'admin':
        return Result.error(msg='无权限操作该委托', code=403)

    # 3. 状态校验：仅pending状态可执行接受/拒绝
    if entrust.status != 'pending':
        return Result.error(msg='当前状态不可执行该操作，仅待确认状态的委托可处理', code=400)

    # 4. 获取处理动作
    action = data.get('action', '').strip()
    if action not in ['accept', 'reject']:
        return Result.error(msg='action参数非法，仅支持accept或reject', code=400)

    remark = data.get('remark', '').strip()

    # 5. 执行处理
    try:
        if action == 'accept':
            entrust.status = 'accepted'
        else:  # reject
            entrust.status = 'canceled'

        if remark:
            entrust.remark = remark

        # 状态变更后，重置用户的进展已读状态，让用户能看到新提醒
        entrust.is_progress_read = False

        db.session.commit()

        return Result.success(data=build_entrust_detail(entrust), msg='委托处理成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='处理失败，请稍后重试', code=500)


# ==================== 接口3：更新委托状态（推进流程） ====================
@contract_bp.route('/status/<int:entrust_id>', methods=['PUT'])
@jwt_required()
def update_entrust_status(entrust_id):
    """
    更新委托状态接口（推进流程）
    请求方式：PUT
    请求路径：/api/contract/status/<int:entrust_id>
    访问权限：登录用户（仅受托律师本人、管理员可操作）

    路径参数：entrust_id 委托记录ID

    请求参数（JSON Body）：
    - status：字符串，必填，目标状态，可选值 processing / completed
    - remark：字符串，选填，状态变更备注
    """
    data = request.get_json()
    current_user_id = int(get_jwt_identity())

    # 1. 校验委托存在性
    entrust = CaseEntrust.query.get(entrust_id)
    if not entrust:
        return Result.error(msg='委托记录不存在', code=400)

    # 2. 权限校验
    current_user = User.query.get(current_user_id)
    if entrust.lawyer_id != current_user_id and current_user.role != 'admin':
        return Result.error(msg='无权限操作该委托', code=403)

    # 3. 获取目标状态
    new_status = data.get('status', '').strip()
    if new_status not in ['processing', 'completed']:
        return Result.error(msg='status参数非法，仅支持processing或completed', code=400)

    remark = data.get('remark', '').strip()

    # 4. 状态流转校验
    is_valid, error_msg = validate_status_transition(entrust.status, new_status)
    if not is_valid:
        return Result.error(msg=error_msg, code=400)

    # 5. 更新状态
    try:
        entrust.status = new_status
        if remark:
            entrust.remark = remark

        # 状态变更后，重置用户的进展已读状态，让用户能看到新提醒
        entrust.is_progress_read = False

        db.session.commit()

        return Result.success(data=build_entrust_detail(entrust), msg='状态更新成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='状态更新失败，请稍后重试', code=500)


# ==================== 接口4：取消委托申请 ====================
@contract_bp.route('/cancel/<int:entrust_id>', methods=['PUT'])
@jwt_required()
def cancel_entrust(entrust_id):
    """
    取消委托申请接口
    请求方式：PUT
    请求路径：/api/contract/cancel/<int:entrust_id>
    访问权限：登录用户（仅委托人本人、管理员可操作）

    路径参数：entrust_id 委托记录ID
    """
    current_user_id = int(get_jwt_identity())

    # 1. 校验委托存在性
    entrust = CaseEntrust.query.get(entrust_id)
    if not entrust:
        return Result.error(msg='委托记录不存在', code=400)

    # 2. 权限校验：仅委托人本人或管理员可取消
    current_user = User.query.get(current_user_id)
    if entrust.user_id != current_user_id and current_user.role != 'admin':
        return Result.error(msg='无权限取消该委托', code=403)

    # 3. 状态校验：仅pending状态可取消
    if entrust.status != 'pending':
        return Result.error(msg='当前状态不可取消，仅待确认状态的委托可取消', code=400)

    # 4. 更新状态
    try:
        entrust.status = 'canceled'
        db.session.commit()

        return Result.success(msg='委托已取消')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='取消失败，请稍后重试', code=500)


# ==================== 接口5：上传委托合同文件 ====================
@contract_bp.route('/upload/<int:entrust_id>', methods=['POST'])
@jwt_required()
def upload_contract(entrust_id):
    """
    上传委托合同文件接口
    请求方式：POST
    请求路径：/api/contract/upload/<int:entrust_id>
    访问权限：登录用户（仅受托律师本人、管理员可操作）
    请求格式：multipart/form-data

    路径参数：entrust_id 委托记录ID

    请求参数：
    - contract_file：文件，必填，合同文件
    """
    current_user_id = int(get_jwt_identity())

    # 1. 校验委托存在性
    entrust = CaseEntrust.query.get(entrust_id)
    if not entrust:
        return Result.error(msg='委托记录不存在', code=400)

    # 2. 权限校验
    current_user = User.query.get(current_user_id)
    if entrust.lawyer_id != current_user_id and current_user.role != 'admin':
        return Result.error(msg='无权限操作该委托', code=403)

    # 3. 校验文件
    if 'contract_file' not in request.files:
        return Result.error(msg='请上传合同文件', code=400)

    file = request.files['contract_file']
    if file.filename == '':
        return Result.error(msg='请上传合同文件', code=400)

    # 4. 保存文件
    relative_path, original_filename = save_contract_file(file)
    if relative_path is None:
        return Result.error(msg=original_filename, code=400)

    # 5. 更新数据库
    try:
        entrust.contract_file = relative_path
        db.session.commit()

        return Result.success(data={
            'id': entrust.id,
            'contract_file': relative_path,
            'original_filename': original_filename,
            'status': entrust.status
        }, msg='合同上传成功')

    except Exception as e:
        db.session.rollback()
        return Result.error(msg='上传失败，请稍后重试', code=500)


# ==================== 接口6：委托列表分页查询 ====================
@contract_bp.route('/list', methods=['GET'])
@jwt_required()
def get_entrust_list():
    """
    委托列表分页查询接口
    请求方式：GET
    请求路径：/api/contract/list
    访问权限：登录用户（所有角色）

    请求参数（Query）：
    - page：整数，选填，默认1，页码
    - page_size：整数，选填，默认10，每页条数
    - status：字符串，选填，按状态筛选
    - role_view：字符串，选填，枚举值 my_entrust / my_accept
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

    status = request.args.get('status', '').strip()
    status_in = request.args.get('status_in', '').strip()
    role_view = request.args.get('role_view', '').strip()
    sort_by = request.args.get('sort_by', 'create_time').strip()
    sort_order = request.args.get('sort_order', 'desc').strip()

    # 1. 根据当前用户角色和role_view参数筛选数据范围
    current_user = User.query.get(current_user_id)

    if current_user.role == 'user':
        # 普通用户：仅查询自己发起的委托
        query = CaseEntrust.query.filter_by(user_id=current_user_id)
    elif current_user.role == 'lawyer':
        # 律师角色
        if role_view == 'my_entrust':
            # 查询自己发起的委托（极少场景）
            query = CaseEntrust.query.filter_by(user_id=current_user_id)
        else:
            # 默认查询自己受托的委托
            query = CaseEntrust.query.filter_by(lawyer_id=current_user_id)
    else:
        # 管理员：可查看全部委托
        query = CaseEntrust.query

    # 2. 状态筛选
    if status:
        query = query.filter_by(status=status)
    elif status_in:
        status_list = [s.strip() for s in status_in.split(',') if s.strip()]
        if status_list:
            query = query.filter(CaseEntrust.status.in_(status_list))

    # 3. 排序
    valid_sort_fields = ['create_time', 'update_time']
    if sort_by not in valid_sort_fields:
        sort_by = 'create_time'
    if sort_order not in ['asc', 'desc']:
        sort_order = 'desc'

    if sort_by == 'update_time':
        if sort_order == 'desc':
            query = query.order_by(CaseEntrust.update_time.desc())
        else:
            query = query.order_by(CaseEntrust.update_time.asc())
    else:
        if sort_order == 'desc':
            query = query.order_by(CaseEntrust.create_time.desc())
        else:
            query = query.order_by(CaseEntrust.create_time.asc())

    # 统计总数
    total = query.count()
    offset = (page - 1) * page_size
    entrusts = query.offset(offset).limit(page_size).all()

    # 3. 关联查询双方用户基础信息
    entrust_list = []
    for entrust in entrusts:
        # 委托人信息
        user = User.query.get(entrust.user_id)
        # 受托律师信息
        lawyer = User.query.get(entrust.lawyer_id)
        lawyer_profile = LawyerProfile.query.filter_by(user_id=entrust.lawyer_id).first()

        entrust_list.append({
            'id': entrust.id,
            'user_id': entrust.user_id,
            'lawyer_id': entrust.lawyer_id,
            'title': entrust.title,
            'status': entrust.status,
            'amount': float(entrust.amount) if entrust.amount else None,
            'contract_file': entrust.contract_file,
            'create_time': entrust.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'user_info': {
                'user_id': user.id,
                'username': user.username,
                'avatar': user.avatar
            } if user else None,
            'lawyer_info': {
                'user_id': lawyer.id,
                'username': lawyer.username,
                'avatar': lawyer.avatar,
                'real_name': lawyer_profile.real_name if lawyer_profile else lawyer.username,
                'practice_field': lawyer_profile.practice_field if lawyer_profile else ''
            } if lawyer else None
        })

    return Result.page_success(
        data_list=entrust_list,
        total=total,
        page=page,
        page_size=page_size
    )


# ==================== 接口7：委托详情查询 ====================
@contract_bp.route('/detail/<int:entrust_id>', methods=['GET'])
@jwt_required()
def get_entrust_detail(entrust_id):
    """
    委托详情查询接口
    请求方式：GET
    请求路径：/api/contract/detail/<int:entrust_id>
    访问权限：登录用户（委托双方、管理员可查看）

    路径参数：entrust_id 委托记录ID
    """
    current_user_id = int(get_jwt_identity())

    # 1. 校验委托存在性
    entrust = CaseEntrust.query.get(entrust_id)
    if not entrust:
        return Result.error(msg='委托记录不存在', code=400)

    # 2. 权限校验：委托双方或管理员
    current_user = User.query.get(current_user_id)
    if entrust.user_id != current_user_id and entrust.lawyer_id != current_user_id and current_user.role != 'admin':
        return Result.error(msg='无权限查看该委托详情', code=403)

    # 3. 返回完整信息
    return Result.success(data=build_entrust_detail(entrust), msg='获取成功')


# ==================== 接口8：标记所有进展为已读 ====================
@contract_bp.route('/mark-progress-read', methods=['PUT'])
@jwt_required()
def mark_progress_read():
    """
    标记所有委托进展为已读接口
    请求方式：PUT
    请求路径：/api/contract/mark-progress-read
    访问权限：登录用户（仅普通用户）
    """
    current_user_id = int(get_jwt_identity())

    # 1. 校验当前登录用户角色必须为user
    current_user = User.query.get(current_user_id)
    if not current_user or current_user.role != 'user':
        return Result.error(msg='无权限操作', code=403)

    try:
        # 将当前用户所有非pending状态的委托标记为已读
        updated = CaseEntrust.query.filter(
            CaseEntrust.user_id == current_user_id,
            CaseEntrust.status != 'pending',
            CaseEntrust.is_progress_read == False
        ).update(
            {CaseEntrust.is_progress_read: True},
            synchronize_session=False
        )
        db.session.commit()
        return Result.success(data={'marked_count': updated}, msg='已全部标记为已读')
    except Exception as e:
        db.session.rollback()
        return Result.error(msg='标记已读失败，请稍后重试', code=500)
