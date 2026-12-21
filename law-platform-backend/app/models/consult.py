"""
咨询会话和消息数据模型
包含ConsultSession咨询会话表和ConsultMessage咨询消息表
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app import db


class ConsultSession(db.Model):
    """咨询会话表"""
    __tablename__ = 'consult_session'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('sys_user.id', ondelete='CASCADE'), nullable=False, index=True)
    lawyer_id = Column(Integer, ForeignKey('sys_user.id', ondelete='CASCADE'), nullable=False, index=True)
    status = Column(Enum('ongoing', 'closed', name='session_status'), default='ongoing', nullable=False)
    last_message = Column(String(500), nullable=True)
    last_msg_time = Column(DateTime, nullable=True)
    create_time = Column(DateTime, default=datetime.now, nullable=False)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # 关联消息列表
    messages = relationship('ConsultMessage', backref='session', cascade='all, delete-orphan')


class ConsultMessage(db.Model):
    """咨询消息表"""
    __tablename__ = 'consult_message'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey('consult_session.id', ondelete='CASCADE'), nullable=False, index=True)
    sender_type = Column(Enum('user', 'lawyer', name='sender_type'), nullable=False)
    sender_id = Column(Integer, nullable=False)
    content = Column(Text, nullable=True)
    image_url = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    create_time = Column(DateTime, default=datetime.now, nullable=False)
