"""
统一响应封装工具类
所有接口返回统一格式的JSON响应
"""
from flask import jsonify


class Result:
    """统一响应工具类"""

    @staticmethod
    def success(data=None, msg='操作成功'):
        """
        成功响应
        :param data: 响应数据
        :param msg: 成功消息
        :return: Flask Response对象
        """
        return jsonify({
            'code': 200,
            'msg': msg,
            'data': data
        })

    @staticmethod
    def error(msg='操作失败', code=400, http_status=None):
        """
        错误响应
        :param msg: 错误消息
        :param code: 业务错误码
        :param http_status: 是否同时设置 HTTP 状态码。
            默认 None 表示沿用"HTTP 200 + 业务码"的历史约定（前端拦截器按 code 分支处理）；
            传 True 则使用 code 作为 HTTP 状态码，用于 401/429 这类需要网关、
            浏览器或 axios 拦截器直接识别的场景。
        :return: Flask Response对象
        """
        body = jsonify({
            'code': code,
            'msg': msg,
            'data': None
        })
        if http_status:
            body.status_code = int(code)
        return body

    @staticmethod
    def page_success(data_list, total, page, page_size):
        """
        分页成功响应
        :param data_list: 数据列表
        :param total: 总记录数
        :param page: 当前页码
        :param page_size: 每页数量
        :return: Flask Response对象
        """
        return jsonify({
            'code': 200,
            'msg': '操作成功',
            'data': {
                'list': data_list,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
