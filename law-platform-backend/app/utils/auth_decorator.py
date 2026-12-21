"""
角色权限校验装饰器
基于JWT的claims实现，支持 user / lawyer / admin 三种角色校验
"""
from functools import wraps
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from app.utils.response import Result


def role_required(*roles):
    """
    角色权限装饰器
    :param roles: 允许访问的角色列表，如 @role_required('admin', 'lawyer')
    :return: 装饰器函数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 验证JWT并获取claims
            verify_jwt_in_request()
            claims = get_jwt()
            user_role = claims.get('role', None)

            # 检查用户角色是否在允许的角色列表中
            if user_role not in roles:
                # 返回真实 HTTP 403，与 401/404/429/500 的真实状态码约定保持一致
                return Result.error(msg='权限不足，请联系管理员', code=403, http_status=True)

            return func(*args, **kwargs)
        return wrapper
    return decorator
