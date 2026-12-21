"""
删除指定用户脚本
安全删除流程：先查询确认 → 再执行删除
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User

app = create_app('development')

DELETE_USERNAMES = [
    'user_1782237410',
    'lawyer_1782237410',
    'user_1782237420',
    'lawyer_1782237420',
    'user_1782237457',
    'lawyer_1782237457',
]


def main():
    with app.app_context():
        print("=" * 60)
        print("步骤1：查询确认待删除的用户数据")
        print("=" * 60)
        
        users = User.query.filter(User.username.in_(DELETE_USERNAMES)).all()
        
        if not users:
            print("未找到任何匹配的用户数据，无需删除。")
            return
        
        print(f"共找到 {len(users)} 条匹配数据：")
        print("-" * 60)
        print(f"{'ID':<6} {'用户名':<25} {'角色':<10} {'创建时间'}")
        print("-" * 60)
        for user in users:
            print(f"{user.id:<6} {user.username:<25} {user.role:<10} {user.create_time}")
        print("-" * 60)
        
        # 校验角色是否匹配
        print("\n角色校验：")
        for username in DELETE_USERNAMES:
            expected_role = 'user' if username.startswith('user_') else 'lawyer'
            user = next((u for u in users if u.username == username), None)
            if user:
                if user.role == expected_role:
                    print(f"  ✓ {username} - 角色 {user.role} 符合预期")
                else:
                    print(f"  ⚠ {username} - 角色 {user.role} 与预期 {expected_role} 不符")
            else:
                print(f"  ✗ {username} - 未找到该用户")
        
        print("\n" + "=" * 60)
        print("步骤2：执行删除操作")
        print("=" * 60)
        
        deleted_count = 0
        for user in users:
            print(f"删除用户: {user.username} (ID: {user.id}, 角色: {user.role})")
            db.session.delete(user)
            deleted_count += 1
        
        db.session.commit()
        print(f"\n删除完成，共删除 {deleted_count} 条用户数据。")


if __name__ == '__main__':
    main()