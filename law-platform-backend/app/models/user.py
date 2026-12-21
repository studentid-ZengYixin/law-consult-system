"""
用户和律师详情数据模型
包含User用户表和LawyerProfile律师详情表
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
import bcrypt
from app import db


class User(db.Model):
    """用户表"""
    __tablename__ = 'sys_user'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum('user', 'lawyer', 'admin', name='user_role'), default='user', nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    avatar = Column(String(255), nullable=True)
    is_audit = Column(Integer, default=1, nullable=False)
    create_time = Column(DateTime, default=datetime.now, nullable=False)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # 与律师详情表建立一对一关系
    lawyer_profile = relationship('LawyerProfile', backref='user', uselist=False, cascade='all, delete-orphan')

    def set_password(self, password):
        """使用bcrypt生成密码哈希"""
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def check_password(self, password):
        """校验密码是否正确"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))


class LawyerProfile(db.Model):
    """律师详情表"""
    __tablename__ = 'lawyer_profile'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('sys_user.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    real_name = Column(String(50), nullable=False)
    license_number = Column(String(50), unique=True, nullable=False)
    practice_field = Column(String(100), nullable=False)
    practice_years = Column(Integer, default=0)
    firm_name = Column(String(100), nullable=True)
    region = Column(String(50), nullable=True, index=True, comment='所在地区')
    introduction = Column(Text, nullable=True)
    rating = Column(Float, default=5.0)
    case_count = Column(Integer, default=0)
    create_time = Column(DateTime, default=datetime.now, nullable=False)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
