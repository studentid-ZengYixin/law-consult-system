# 法律咨询平台 - 后端服务镜像
# 与本地开发环境保持一致（Python 3.12）
FROM python:3.12-slim

# 关闭 .pyc 生成、关闭输出缓冲（日志实时可见）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 先装依赖（利用 Docker 层缓存，改代码不重装依赖）
# 国内访问默认 PyPI 易超时，走清华镜像；海外环境可去掉 -i 参数
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn==22.0.0 -i https://pypi.tuna.tsinghua.edu.cn/simple

# 再拷贝源码（.dockerignore 已排除 .env / .venv / uploads 等）
COPY . .

EXPOSE 5000

# 启动：先幂等初始化数据库（建库/建表/灌测试数据/建 FULLTEXT 索引），再起 gunicorn。
# gthread + 多线程：SSE 流式问答是长连接，线程模型比默认 sync 更能扛并发。
CMD ["sh", "-c", "python init_db.py && gunicorn -w 2 -b 0.0.0.0:5000 --timeout 120 --worker-class gthread --threads 4 wsgi:app"]
