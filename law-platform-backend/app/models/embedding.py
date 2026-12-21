"""
文档向量缓存模型

设计目的：
    原实现每次请求都对全表逐条调用 embedding 接口（O(N) 次外部 HTTP 调用），
    既慢又不可用（DeepSeek 未开放 embeddings 接口，异常被 except 静默吞掉）。
    改为「离线预计算 + 向量落库 + 内存矩阵缓存」：
        1. 文档向量由 scripts/build_embeddings.py 一次性算好写入本表；
        2. 查询时只算 1 次 query 向量，然后与内存矩阵做余弦；
        3. text_hash 用于增量更新，正文未变则跳过重新计算。
"""
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, LargeBinary, UniqueConstraint, Index

from app import db


class DocEmbedding(db.Model):
    """文档向量缓存表（判例 / 法律知识共用）"""
    __tablename__ = 'doc_embedding'
    __table_args__ = (
        UniqueConstraint('doc_type', 'doc_id', 'model', name='uk_doc_model'),
        Index('idx_doc_type_model', 'doc_type', 'model'),
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
        },
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    doc_type = Column(String(20), nullable=False, comment='文档类型 case / knowledge')
    doc_id = Column(Integer, nullable=False, comment='业务表主键')
    model = Column(String(64), nullable=False, comment='向量模型标识，切换模型自动失效')
    dim = Column(Integer, nullable=False, comment='向量维度')
    text_hash = Column(String(40), nullable=False, comment='原文 SHA1，用于增量更新')
    vector = Column(LargeBinary, nullable=False, comment='float32 小端序向量字节')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    def __repr__(self):
        return f'<DocEmbedding {self.doc_type}:{self.doc_id} {self.model} dim={self.dim}>'
