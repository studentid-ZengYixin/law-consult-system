"""
gunicorn 生产入口
启动命令：gunicorn -w 2 -b 0.0.0.0:5000 --worker-class gthread --threads 4 wsgi:app
"""
from app import create_app

app = create_app('production')
