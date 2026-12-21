from app import create_app, db
from app.models.user import LawyerProfile

app = create_app()

firm_prefixes = {
    '北京': ['北京金诚', '北京中伦', '北京君合', '北京大成', '北京炜衡'],
    '上海': ['上海锦天城', '上海国浩', '上海建纬', '上海协力', '上海邦信阳'],
    '广州': ['广州广信', '广州金桥', '广州恒福', '广州岭南', '广州正平'],
    '深圳': ['深圳华商', '深圳信达', '深圳万商', '深圳国晖', '深圳晟典'],
    '天津': ['天津张盈', '天津四方', '天津行通', '天津华盛理', '天津昭元'],
    '杭州': ['杭州天册', '杭州六和', '杭州浙杭', '杭州金道', '杭州中汇'],
    '南京': ['南京三法律师', '南京法德永衡', '南京高的', '南京锦天城', '南京大成'],
    '南昌': ['南昌豫章', '江西华邦', '江西求正沃德', '江西阳明', '南昌大成']
}

firm_suffixes = ['同达律师事务所', '律师事务所', '联合律师事务所', '律师事务所', '信达律师事务所']

with app.app_context():
    profiles = LawyerProfile.query.all()
    
    for i, profile in enumerate(profiles):
        region = profile.region or '南昌'
        prefix_list = firm_prefixes.get(region, firm_prefixes['南昌'])
        prefix = prefix_list[i % len(prefix_list)]
        
        profile.firm_name = prefix + '律师事务所'
    
    db.session.commit()
    print(f"已更新{len(profiles)}条律师事务所名称，使其与地区匹配")

print("更新完成")
