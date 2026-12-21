"""
数据库迁移脚本：为case_entrust表添加is_lawyer_read字段
用于标记律师是否已查看委托申请
"""
from app import create_app, db
from app.models.contract import CaseEntrust

app = create_app('development')

with app.app_context():
    # 检查字段是否已存在
    inspector = db.inspect(db.engine)
    columns = [col['name'] for col in inspector.get_columns('case_entrust')]
    
    if 'is_lawyer_read' not in columns:
        print("添加 is_lawyer_read 字段...")
        from sqlalchemy import text
        db.session.execute(text("ALTER TABLE case_entrust ADD COLUMN is_lawyer_read TINYINT(1) DEFAULT 0 NOT NULL COMMENT '律师是否已读取委托'"))
        db.session.commit()
        print("字段添加成功！")
    else:
        print("is_lawyer_read 字段已存在，跳过迁移。")
