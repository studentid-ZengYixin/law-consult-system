"""
鉴权相关工具函数
"""
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def get_current_user_claims():
    """从 JWT 解析当前登录用户的 user_id 与 role。

    供需要「鉴权 + 取身份」的内部函数使用；未登录/令牌过期会抛 JWT 异常，
    由全局 401 处理器统一返回 401（不会被业务层 except Exception 吞掉）。
    """
    verify_jwt_in_request()
    claims = get_jwt()
    return {
        'user_id': claims.get('user_id'),
        'role': claims.get('role')
    }
