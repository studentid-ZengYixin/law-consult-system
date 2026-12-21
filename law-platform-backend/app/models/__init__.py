"""
数据模型统一导出入口
所有模型类必须在此文件中导入并导出，供外部模块统一使用
"""
from app import db
from app.models.user import User, LawyerProfile
from app.models.consult import ConsultSession, ConsultMessage
from app.models.contract import CaseEntrust
from app.models.case import LegalCase, LegalKnowledge
from app.models.ai_chat import AiChatRecord
from app.models.embedding import DocEmbedding

# 统一导出
__all__ = [
    'db',
    'User',
    'LawyerProfile',
    'ConsultSession',
    'ConsultMessage',
    'CaseEntrust',
    'LegalCase',
    'LegalKnowledge',
    'AiChatRecord',
    'DocEmbedding'
]
