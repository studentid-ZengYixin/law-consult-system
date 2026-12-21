"""
全局异常处理器
捕获所有HTTP异常、业务异常、数据库异常，统一返回错误格式

关于 HTTP 状态码：
    历史实现统一返回 HTTP 200 + 业务 code，前端拦截器也按 code 分支处理。
    这里对 401 / 404 / 405 / 500 同时设置真实状态码：网关限流、浏览器、
    axios 的错误分支以及监控告警都依赖真实状态码，body 内的 code 保持不变，
    前端两条分支行为一致，不会破坏既有逻辑。
"""
import traceback
from flask import jsonify
from flask_jwt_extended.exceptions import NoAuthorizationError, JWTDecodeError, WrongTokenError
from werkzeug.exceptions import NotFound, MethodNotAllowed, InternalServerError
from app.utils.response import Result


def register_exception_handler(app):
    """
    注册全局异常处理器
    :param app: Flask应用实例
    """

    # 404 Not Found - 请求的资源不存在
    @app.errorhandler(NotFound)
    def handle_not_found(e):
        return Result.error(msg='请求的资源不存在', code=404, http_status=True)

    # 405 Method Not Allowed - 请求方法不支持
    @app.errorhandler(MethodNotAllowed)
    def handle_method_not_allowed(e):
        return Result.error(msg='请求方法不支持', code=405, http_status=True)

    # 401 未登录
    @app.errorhandler(NoAuthorizationError)
    def handle_no_authorization(e):
        return Result.error(msg='未登录，请先登录', code=401, http_status=True)

    # 401 JWT解码失败
    @app.errorhandler(JWTDecodeError)
    def handle_jwt_decode_error(e):
        return Result.error(msg='登录已过期，请重新登录', code=401, http_status=True)

    # 401 错误的token
    @app.errorhandler(WrongTokenError)
    def handle_wrong_token(e):
        return Result.error(msg='无效的登录凭证', code=401, http_status=True)

    # 500 服务器内部错误
    @app.errorhandler(InternalServerError)
    def handle_internal_error(e):
        return Result.error(msg='服务器内部错误', code=500, http_status=True)

    # 所有其他未知异常
    @app.errorhandler(Exception)
    def handle_all_exception(e):
        # 打印完整异常堆栈到控制台
        traceback.print_exc()
        return Result.error(msg='服务器内部错误', code=500, http_status=True)
