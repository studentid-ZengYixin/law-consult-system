"""
全局配置文件
包含基础配置类及不同环境的配置派生
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

# 统一在这里加载 .env，避免只有 import 到 ai_chat 时才加载导致配置不生效
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))


class Config:
    """基础配置类"""
    # Flask密钥，用于 session 加密（生产必须通过环境变量注入随机值，勿用默认值）
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-me')

    # JWT 密钥（生产必须通过环境变量注入随机值，勿用默认值）
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'dev-jwt-secret-key-change-me')
    # JWT访问令牌有效期设置为24小时
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # 数据库连接配置：优先读 DATABASE_URL 环境变量，未配置时回退到本地开发默认值
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'mysql+pymysql://root:123456@127.0.0.1:3306/law_platform?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # 开发环境可开启SQL日志（默认关闭，需要时设 SQLALCHEMY_ECHO=1）
    SQLALCHEMY_ECHO = os.getenv('SQLALCHEMY_ECHO', '0') == '1'

    # 文件上传配置
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    # 限制单文件上传最大16MB
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # ==================== 检索排序配置 ====================
    # 四层加权权重（权重之和必须为 1.0）
    # 取值依据见 docs/评测报告.md 的网格搜索结果，可在不重启代码的情况下通过环境变量覆盖
    SIMILARITY_WEIGHTS = {
        'keyword': float(os.getenv('WEIGHT_KEYWORD', '0.20')),
        'semantic': float(os.getenv('WEIGHT_SEMANTIC', '0.40')),
        'element': float(os.getenv('WEIGHT_ELEMENT', '0.10')),
        'fulltext': float(os.getenv('WEIGHT_FULLTEXT', '0.30')),
    }
    # 两步式相似匹配的粗筛条数
    SIMILARITY_ROUGH_TOP_K = int(os.getenv('SIMILARITY_ROUGH_TOP_K', '100'))

    # ==================== 向量化配置 ====================
    # local  : 本地字符 n-gram 哈希向量（零依赖、可复现、离线可用）
    # openai : 任意 OpenAI 兼容 /embeddings 接口（如硅基流动 bge-m3、通义 text-embedding-v3）
    EMBEDDING_PROVIDER = os.getenv('EMBEDDING_PROVIDER', 'local')
    EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', '')
    EMBEDDING_BASE_URL = os.getenv('EMBEDDING_BASE_URL', '')
    EMBEDDING_API_KEY = os.getenv('EMBEDDING_API_KEY', '')
    EMBEDDING_DIM = int(os.getenv('EMBEDDING_DIM', '256'))
    EMBEDDING_BATCH_SIZE = int(os.getenv('EMBEDDING_BATCH_SIZE', '16'))
    EMBEDDING_TIMEOUT = int(os.getenv('EMBEDDING_TIMEOUT', '20'))
    # 向量检索相似度阈值：本地哈希向量相似度分布偏低，默认阈值更宽松
    RAG_SIMILARITY_THRESHOLD = float(os.getenv('RAG_SIMILARITY_THRESHOLD', '0'))
    RAG_MAX_CONTEXT = int(os.getenv('RAG_MAX_CONTEXT', '7'))

    # ==================== LLM 配置 ====================
    LLM_API_KEY = os.getenv('LLM_API_KEY', '')
    LLM_BASE_URL = os.getenv('LLM_BASE_URL', 'https://api.deepseek.com/v1')
    LLM_MODEL = os.getenv('LLM_MODEL', 'deepseek-chat')
    LLM_TIMEOUT = int(os.getenv('LLM_TIMEOUT', '60'))

    # ==================== 限流配置 ====================
    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', '1') == '1'
    # 是否信任反向代理注入的 X-Forwarded-For（默认关闭）。
    # 仅当部署在 Nginx 等反代之后、且反代已覆盖/清理 XFF 时才开启，
    # 否则攻击者可伪造 XFF 轮换 IP 绕过限流。
    TRUST_PROXY_HEADERS = os.getenv('TRUST_PROXY_HEADERS', '0') == '1'
    # 配置后启用 Redis 共享限流（多进程/多实例部署），未配置则使用进程内滑动窗口
    REDIS_URL = os.getenv('REDIS_URL', '')


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    SQLALCHEMY_ECHO = False


# 配置映射字典
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
