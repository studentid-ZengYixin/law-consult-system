"""
清理重复用户脚本
删除之前初始化脚本创建的重复用户
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User

app = create_app('development')

with app.app_context():
    # 需要删除的重复用户（之前脚本创建的新用户）
    duplicate_usernames = ['wanghao', 'lixue', 'chenfeng', 'liuwen', 'zhoujianming']
    
    for username in duplicate_usernames:
        users = User.query.filter_by(username=username).all()
        if len(users) > 1:
            # 保留第一个（更新后的原用户），删除其他重复用户
            for i, user in enumerate(users[1:], 1):
                print(f"删除重复用户: {username} (ID: {user.id})")
                db.session.delete(user)
        elif len(users) == 1:
            print(f"用户 {username} 无重复")
        else:
            print(f"用户 {username} 不存在")
    
    db.session.commit()
    print("重复用户清理完成！")