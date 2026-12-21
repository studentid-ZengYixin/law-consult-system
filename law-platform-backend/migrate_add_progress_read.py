"""
数据库迁移脚本：为case_entrust表添加is_progress_read字段
执行方式：在law-platform-backend目录下运行 python migrate_add_progress_read.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import CaseEntrust
from sqlalchemy import text

app = create_app()

with app.app_context():
    try:
        # 检查字段是否已存在
        result = db.session.execute(text(
            "SELECT COUNT(*) FROM information_schema.columns "
            "WHERE table_schema = DATABASE() "
            "AND table_name = 'case_entrust' "
            "AND column_name = 'is_progress_read'"
        ))
        column_exists = result.scalar() > 0

        if column_exists:
            print("字段 is_progress_read 已存在，无需添加")
        else:
            # 添加字段
            db.session.execute(text(
                "ALTER TABLE case_entrust "
                "ADD COLUMN is_progress_read TINYINT(1) NOT NULL DEFAULT 0 "
                "COMMENT '用户是否已读取进展' "
                "AFTER remark"
            ))
            db.session.commit()
            print("成功添加字段 is_progress_read")

        # 初始化现有数据：所有非pending状态的委托默认未读
        updated = CaseEntrust.query.filter(
            CaseEntrust.status != 'pending',
            CaseEntrust.is_progress_read == 0
        ).update(
            {CaseEntrust.is_progress_read: False},
            synchronize_session=False
        )
        db.session.commit()
        print(f"已初始化 {updated} 条委托的进展读取状态为未读")

    except Exception as e:
        db.session.rollback()
        print(f"迁移失败: {e}")
        raise
