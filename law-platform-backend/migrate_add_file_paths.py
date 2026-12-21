"""
数据库迁移脚本：为ai_chat_record表添加file_paths字段
用于存储上传文件路径的JSON数组
"""
from app import create_app, db

app = create_app('development')

with app.app_context():
    inspector = db.inspect(db.engine)
    columns = [col['name'] for col in inspector.get_columns('ai_chat_record')]
    
    if 'file_paths' not in columns:
        print("添加 file_paths 字段...")
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE ai_chat_record ADD COLUMN file_paths TEXT COMMENT '上传文件路径JSON数组'"))
        db.session.commit()
        print("字段添加成功！")
    else:
        print("file_paths 字段已存在，跳过迁移。")
