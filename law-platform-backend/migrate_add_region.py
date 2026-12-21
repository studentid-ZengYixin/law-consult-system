from app import create_app, db
from app.models.user import LawyerProfile

app = create_app()

with app.app_context():
    with db.engine.connect() as conn:
        conn.execute(db.text('ALTER TABLE lawyer_profile ADD COLUMN region VARCHAR(50) NULL COMMENT "所在地区"'))
        conn.commit()
        print("已成功添加region字段")
    
    profiles = LawyerProfile.query.all()
    regions = ['北京', '上海', '广州', '深圳', '天津', '杭州', '南京', '南昌']
    
    for i, profile in enumerate(profiles):
        if not profile.region:
            profile.region = regions[i % len(regions)]
    
    db.session.commit()
    print(f"已为{len(profiles)}条律师档案添加地区信息")

print("迁移完成")