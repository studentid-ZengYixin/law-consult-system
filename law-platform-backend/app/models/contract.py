"""
案件委托数据模型
包含CaseEntrust案件委托表
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, DECIMAL, ForeignKey
from app import db


class CaseEntrust(db.Model):
    """案件委托表"""
    __tablename__ = 'case_entrust'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('sys_user.id', ondelete='CASCADE'), nullable=False, index=True)
    lawyer_id = Column(Integer, ForeignKey('sys_user.id', ondelete='CASCADE'), nullable=False, index=True)
    title = Column(String(200), nullable=False, comment='委托标题')
    description = Column(Text, nullable=True, comment='案件详细描述')
    status = Column(Enum('pending', 'accepted', 'processing', 'completed', 'canceled', name='entrust_status'), default='pending', nullable=False, comment='委托状态')
    contract_file = Column(String(255), nullable=True, comment='合同文件地址')
    amount = Column(DECIMAL(10, 2), nullable=True, comment='委托金额')
    remark = Column(String(500), nullable=True, comment='备注')
    is_progress_read = Column(db.Boolean, default=False, nullable=False, comment='用户是否已读取进展')
    is_lawyer_read = Column(db.Boolean, default=False, nullable=False, comment='律师是否已读取委托')
    create_time = Column(DateTime, default=datetime.now, nullable=False)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
