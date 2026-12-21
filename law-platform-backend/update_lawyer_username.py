"""
更新律师用户名脚本
将原用户名更新为与真实姓名对应的用户名
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User

app = create_app('development')

with app.app_context():
    # 更新用户名映射
    username_mapping = [
        ('testlawyer', 'wanghao', 'wanghao@example.com'),
        ('newlawyer001', 'lixue', 'lixue@example.com'),
        ('lawyer_1782_1', 'chenfeng', 'chenfeng@example.com'),
        ('lawyer_1782_2', 'liuwen', 'liuwen@example.com'),
        ('lawyer_1782_3', 'zhoujianming', 'zhoujianming@example.com'),
    ]

    for old_username, new_username, new_email in username_mapping:
        user = User.query.filter_by(username=old_username).first()
        if user:
            user.username = new_username
            user.email = new_email
            print(f"更新用户: {old_username} -> {new_username}")
        else:
            print(f"用户 {old_username} 不存在，跳过")

    db.session.commit()
    print("所有用户名更新完成！")