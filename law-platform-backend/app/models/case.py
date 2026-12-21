"""
法律判例和知识库数据模型
包含LegalCase法律判例表和LegalKnowledge法律知识智能检索表
"""
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Text, DateTime, Date
from app import db


class LegalCase(db.Model):
    """法律判例表"""
    __tablename__ = 'legal_case'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_number = Column(String(100), unique=True, nullable=False, comment='案号')
    title = Column(String(255), nullable=False, comment='案件标题')
    case_type = Column(String(50), nullable=False, index=True, comment='案件类型')
    court = Column(String(100), nullable=True, comment='审理法院')
    judgment_date = Column(Date, nullable=True, comment='判决日期')
    facts = Column(Text, nullable=False, comment='案情事实')
    judgment = Column(Text, nullable=False, comment='判决结果')
    legal_basis = Column(Text, nullable=True, comment='法律依据')
    create_time = Column(DateTime, default=datetime.now, nullable=False)
    # 注意：FULLTEXT全文索引需要在db.create_all()之后手动创建
    # 请运行 init_db.py 初始化脚本，它会自动创建 WITH PARSER ngram 的全文索引


class LegalKnowledge(db.Model):
    """法律知识智能检索表"""
    __tablename__ = 'legal_knowledge'
    __table_args__ = {
        'mysql_engine': 'InnoDB',
        'mysql_charset': 'utf8mb4',
        'mysql_collate': 'utf8mb4_unicode_ci'
    }

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False, comment='知识标题')
    category = Column(String(50), nullable=False, index=True, comment='分类')
    content = Column(Text, nullable=False, comment='知识内容')
    create_time = Column(DateTime, default=datetime.now, nullable=False)
