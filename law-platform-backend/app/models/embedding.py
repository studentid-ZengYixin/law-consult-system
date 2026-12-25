"""
文档向量缓存模型（chunk 级）

设计演进：
    v1（文档级）：一条文档一个向量，命中后整篇截断 500 字喂给模型。
        问题：长文档只有一小段相关时，向量被整篇内容稀释，且上下文里混入大量无关文字。
    v2（chunk 级）：文档先自适应分块，每块一个向量；命中返回 chunk 原文。
        短文档（判例事实平均仅 100 字）仍为单块，避免切分破坏语义完整性。

字段说明：
    chunk_index  文档内的块序号，0 起；单块文档恒为 0
    chunk_text   该块原文，用于命中后直接构造上下文，避免回查业务表截断
    text_hash    块原文的 SHA1，用于增量更新（正文没变则跳过重新向量化）
    model        向量模型标识，切换模型后旧向量自动失效、不会混用

唯一约束 (doc_type, doc_id, chunk_index, model)：
    保证同一文档同一块在同一模型下只有一条记录，重复构建是幂等的。
"""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, LargeBinary, UniqueConstraint, Index,
)

from app import db


class DocEmbedding(db.Model):
    """文档向量缓存表（判例 / 法律知识共用，chunk 级）"""
    __tablename__ = 'doc_embedding'
    __table_args__ = (
        UniqueConstraint('doc_type', 'doc_id', 'chunk_index', 'model', name='uk_doc_chunk_model'),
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
    chunk_index = Column(Integer, nullable=False, default=0, comment='文档内块序号，0 起')
    chunk_text = Column(Text, nullable=True, comment='块原文，命中后直接用于构造上下文')
    model = Column(String(64), nullable=False, comment='向量模型标识，切换模型自动失效')
    dim = Column(Integer, nullable=False, comment='向量维度')
    text_hash = Column(String(40), nullable=False, comment='块原文 SHA1，用于增量更新')
    vector = Column(LargeBinary, nullable=False, comment='float32 小端序向量字节')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    def __repr__(self):
        return (f'<DocEmbedding {self.doc_type}:{self.doc_id}#{self.chunk_index} '
                f'{self.model} dim={self.dim}>')
