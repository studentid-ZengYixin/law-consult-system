from app import create_app, db
from app.models.user import LawyerProfile

app = create_app()

firm_names = {
    '北京': [
        '北京金诚同达律师事务所',
        '北京中伦律师事务所',
        '北京君合律师事务所',
        '北京大成律师事务所',
        '北京炜衡律师事务所',
        '北京盈科律师事务所',
        '北京京师律师事务所',
        '北京德恒律师事务所',
    ],
    '上海': [
        '上海锦天城律师事务所',
        '上海国浩律师事务所',
        '上海建纬律师事务所',
        '上海协力律师事务所',
        '上海邦信阳中建中汇律师事务所',
        '上海申浩律师事务所',
        '上海海华永泰律师事务所',
        '上海融孚律师事务所',
    ],
    '广州': [
        '广州广信君达律师事务所',
        '广州金桥百信律师事务所',
        '广州恒福律师事务所',
        '广州岭南律师事务所',
        '广州正平天成律师事务所',
        '广州法制盛邦律师事务所',
        '广州国鼎律师事务所',
        '广州合邦律师事务所',
    ],
    '深圳': [
        '深圳华商律师事务所',
        '深圳信达律师事务所',
        '深圳万商天勤律师事务所',
        '深圳国晖律师事务所',
        '深圳晟典律师事务所',
        '深圳卓建律师事务所',
        '深圳嘉得信律师事务所',
        '深圳普罗米修律师事务所',
    ],
    '天津': [
        '天津张盈律师事务所',
        '天津四方君汇律师事务所',
        '天津行通律师事务所',
        '天津华盛理律师事务所',
        '天津昭元律师事务所',
        '天津益清律师事务所',
        '天津君辉律师事务所',
        '天津桐江律师事务所',
    ],
    '杭州': [
        '杭州天册律师事务所',
        '杭州六和律师事务所',
        '浙江浙杭律师事务所',
        '浙江金道律师事务所',
        '浙江中汇律师事务所',
        '浙江京衡律师事务所',
        '浙江智仁律师事务所',
        '浙江腾飞金鹰律师事务所',
    ],
    '南京': [
        '江苏三法律师事务所',
        '江苏法德永衡律师事务所',
        '江苏高的律师事务所',
        '南京锦天城律师事务所',
        '南京大成律师事务所',
        '江苏世纪同仁律师事务所',
        '江苏国泰新华律师事务所',
        '江苏长三角律师事务所',
    ],
    '南昌': [
        '江西豫章律师事务所',
        '江西华邦律师事务所',
        '江西求正沃德律师事务所',
        '江西阳明律师事务所',
        '南昌大成律师事务所',
        '江西秦风律师事务所',
        '江西友达律师事务所',
        '江西洪城律师事务所',
    ],
}

with app.app_context():
    profiles = LawyerProfile.query.order_by(LawyerProfile.id).all()
    
    region_counters = {}
    
    for profile in profiles:
        region = profile.region or '南昌'
        if region not in region_counters:
            region_counters[region] = 0
        
        idx = region_counters[region]
        firm_list = firm_names.get(region, firm_names['南昌'])
        profile.firm_name = firm_list[idx % len(firm_list)]
        
        region_counters[region] += 1
    
    db.session.commit()
    print(f"已更新{len(profiles)}条律师事务所名称")
    print("各地区律所名称验证：")
    for region in firm_names.keys():
        region_profiles = [p for p in profiles if p.region == region]
        if region_profiles:
            sample = region_profiles[:2]
            for p in sample:
                print(f"  {region} - {p.real_name} - {p.firm_name}")

print("更新完成")
