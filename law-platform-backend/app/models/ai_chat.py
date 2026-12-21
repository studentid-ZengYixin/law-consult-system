"""
AI聊天记录数据模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from app import db


class AiChatRecord(db.Model):
    """AI聊天记录表"""
    __tablename__ = 'ai_chat_record'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = db.Column(Integer, primary_key=True, autoincrement=True, comment='自增主键')
    user_id = db.Column(Integer, nullable=False, index=True, comment='对话所属用户ID')
    role = db.Column(String(10), nullable=False, comment='消息角色 user用户 / ai助手')
    content = db.Column(Text, nullable=False, comment='对话文本')
    file_paths = db.Column(Text, nullable=True, comment='上传文件路径JSON数组')
    create_time = db.Column(DateTime, default=datetime.now, comment='对话创建时间')

    def to_dict(self):
        file_paths_list = []
        if self.file_paths:
            import json
            try:
                file_paths_list = json.loads(self.file_paths)
            except:
                file_paths_list = []
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'role': self.role,
            'content': self.content,
            'file_paths': file_paths_list,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None
        }
