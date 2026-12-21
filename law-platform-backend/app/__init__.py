"""
Flask应用工厂
核心初始化入口，使用工厂模式避免循环导入问题
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, verify_jwt_in_request
from flask_cors import CORS
from app.config import config_map
from app.utils.exception import register_exception_handler
from app.utils.response import Result

# 在模块级别初始化SQLAlchemy实例，供models层统一导入使用
db = SQLAlchemy()


def _configure_logging(app):
    """集中配置日志：控制台 + 文件轮转（生产环境报错可落盘排查）"""
    root = logging.getLogger()
    # 多次 create_app（如测试）时避免重复添加 handler
    if root.handlers:
        return

    root.setLevel(logging.INFO)
    fmt = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] %(message)s')

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    # 测试环境不落盘，避免污染工作区
    if not app.config.get('TESTING'):
        log_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, 'app.log'),
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setFormatter(fmt)
        root.addHandler(file_handler)


def create_app(config_name='development', config_overrides=None):
    """
    Flask应用工厂函数
    :param config_name: 配置名称，默认为development
    :param config_overrides: 配置覆盖字典（测试环境注入 sqlite / 关闭限流等）
    :return: Flask应用实例
    """
    app = Flask(__name__)

    # 1. 加载配置
    config_class = config_map.get(config_name, config_map['default'])
    app.config.from_object(config_class)
    if config_overrides:
        app.config.update(config_overrides)

    # 设置请求编码为UTF-8
    app.config['JSON_AS_ASCII'] = False

    # 集中配置日志（控制台 + 文件轮转）
    _configure_logging(app)

    # 2. 初始化SQLAlchemy
    db.init_app(app)

    # 3. 初始化JWTManager
    jwt = JWTManager(app)

    # 4. 初始化CORS
    # 支持所有来源，允许前端携带凭证
    CORS(app, supports_credentials=True)

    # 5. 注册全局异常处理器
    register_exception_handler(app)

    # 6. 关闭严格斜杠模式，避免末尾斜杠导致404
    app.url_map.strict_slashes = False

    # 7. 创建上传根目录
    upload_folder = os.path.join(os.path.dirname(__file__), '..', 'uploads')
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)

    # ----------------------------------------
    # 蓝图注册入口
    # ----------------------------------------

    # 注册认证蓝图 /api/auth
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')

    # 注册律师蓝图 /api/lawyer
    from app.routes.lawyer import lawyer_bp
    app.register_blueprint(lawyer_bp, url_prefix='/api/lawyer')

    # 注册咨询蓝图 /api/consult
    from app.routes.consult import consult_bp
    app.register_blueprint(consult_bp, url_prefix='/api/consult')

    # 注册委托蓝图 /api/contract
    from app.routes.contract import contract_bp
    app.register_blueprint(contract_bp, url_prefix='/api/contract')

    # 注册案例蓝图 /api/case
    from app.routes.case import case_bp
    app.register_blueprint(case_bp, url_prefix='/api/case')

    # 注册统计蓝图 /api/stats
    from app.routes.stats import stats_bp
    app.register_blueprint(stats_bp, url_prefix='/api/stats')

    # 注册AI聊天蓝图 /api/ai
    from app.routes.ai_chat import ai_chat_bp
    app.register_blueprint(ai_chat_bp, url_prefix='/api/ai')

    # ----------------------------------------
    # 根路径欢迎接口
    # ----------------------------------------
    @app.route('/')
    def index():
        """根路径欢迎信息"""
        return Result.success({
            "project": "在线法律咨询平台后端服务",
            "status": "running",
            "api_prefix": "/api",
            "endpoints": {
                "auth": "/api/auth",
                "lawyer": "/api/lawyer",
                "consult": "/api/consult",
                "contract": "/api/contract",
                "case": "/api/case",
                "stats": "/api/stats",
                "ai": "/api/ai"
            },
            "message": "请通过 /api/xxx 格式访问业务接口"
        })

    # ----------------------------------------
    # 静态文件访问路由（上传资源）
    # ----------------------------------------
    @app.route('/uploads/<path:filename>')
    def serve_upload_file(filename):
        """
        提供上传文件的访问
        :param filename: 文件路径，如 consult/2024/01/xxx.jpg
        """
        # 安全校验：禁止路径遍历
        if '..' in filename or filename.startswith('/'):
            return Result.error('非法文件路径', 400)

        # 获取上传文件目录的绝对路径
        upload_base = os.path.join(os.path.dirname(__file__), '..', 'uploads')
        file_path = os.path.join(upload_base, filename)

        # 安全检查：确保文件在上传目录内
        if not os.path.abspath(file_path).startswith(os.path.abspath(upload_base)):
            return Result.error('非法文件路径', 400)

        # 文档类（合同、上传的法律文书等）为敏感内容，要求登录鉴权；
        # 图片类（头像、咨询配图）为公开展示资源，保持 <img> 直连可用。
        image_exts = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        if ext not in image_exts:
            verify_jwt_in_request()

        try:
            return send_from_directory(upload_base, filename)
        except FileNotFoundError:
            return Result.error('文件不存在', 404)

    # ----------------------------------------
    # 创建各上传子目录
    # ----------------------------------------
    subdirs = ['consult', 'contract']
    for subdir in subdirs:
        subdir_path = os.path.join(upload_folder, subdir)
        if not os.path.exists(subdir_path):
            os.makedirs(subdir_path)

    # 启动时记录所有路由，方便调试（测试环境静默，避免污染输出）
    if not app.config.get('TESTING') and os.getenv('FLASK_SILENT_ROUTES') != '1':
        app.logger.info('已注册路由清单：')
        for rule in app.url_map.iter_rules():
            app.logger.info('  %-30s %s %s', rule.endpoint, sorted(rule.methods), rule.rule)

    return app
