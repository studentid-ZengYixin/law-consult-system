"""
数据库初始化脚本
用于创建数据库表并插入测试数据
执行后全自动完成：建库→建表→插入测试数据
"""
import sys
import os
from datetime import datetime, date

# 将项目根目录添加到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pymysql
from app import create_app, db
from app.models import User, LawyerProfile, ConsultSession, ConsultMessage, CaseEntrust, LegalCase, LegalKnowledge, AiChatRecord


def create_database_if_not_exists():
    """预创建数据库：使用PyMySQL直连MySQL服务器，判断数据库是否存在。
    连接参数优先读环境变量（Docker 下指向 mysql 服务），缺省回退本地开发默认值。"""
    print('正在检查并创建数据库...')
    db_name = os.getenv('DB_NAME', 'law_platform')
    try:
        connection = pymysql.connect(
            host=os.getenv('DB_HOST', '127.0.0.1'),
            port=int(os.getenv('DB_PORT', '3306')),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', '123456'),
            charset='utf8mb4'
        )
        with connection.cursor() as cursor:
            cursor.execute("SHOW DATABASES LIKE %s", (db_name,))
            result = cursor.fetchone()
            if not result:
                cursor.execute(
                    f"CREATE DATABASE `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                connection.commit()
                print(f'  - 数据库 {db_name} 创建成功')
            else:
                print(f'  - 数据库 {db_name} 已存在，跳过')
        connection.close()
        return True
    except Exception as e:
        print(f'  - 数据库创建失败: {e}')
        return False


def init_database():
    """初始化数据库表和测试数据"""
    app = create_app('development')

    with app.app_context():
        # 创建所有表
        print('正在创建数据库表...')
        db.create_all()
        
        # 表结构升级：添加 is_audit 字段
        print('正在检查并升级表结构...')
        try:
            from sqlalchemy import text
            # 检查 sys_user 表是否存在 is_audit 字段
            result = db.session.execute(text("DESCRIBE sys_user"))
            columns = [row[0] for row in result.fetchall()]
            if 'is_audit' not in columns:
                db.session.execute(text("ALTER TABLE sys_user ADD COLUMN is_audit INT DEFAULT 1 NOT NULL"))
                db.session.commit()
                print('  - sys_user 表已添加 is_audit 字段')
            else:
                print('  - sys_user 表 is_audit 字段已存在')
        except Exception as e:
            print(f'  - 表结构检查/升级跳过: {str(e)[:50]}')
        
        print('  - 数据库表创建完成')

        # ========== 创建 FULLTEXT 全文索引 ==========
        print('正在创建 FULLTEXT 全文索引...')
        try:
            # 检查索引是否已存在
            result = db.session.execute(text("SHOW INDEX FROM legal_case WHERE Index_type = 'FULLTEXT'"))
            existing_indexes = [row[2] for row in result.fetchall()]
            
            if not existing_indexes:
                # 创建 FULLTEXT 索引（使用 ngram 分词器支持中文）
                db.session.execute(text("""
                    CREATE FULLTEXT INDEX idx_legal_case_fulltext 
                    ON legal_case (facts, judgment) 
                    WITH PARSER ngram
                """))
                db.session.commit()
                print('  - legal_case 表 FULLTEXT 索引创建成功')
            else:
                print(f'  - legal_case 表 FULLTEXT 索引已存在: {existing_indexes}')
        except Exception as e:
            db.session.rollback()
            print(f'  - legal_case 表 FULLTEXT 索引创建跳过: {str(e)[:80]}')
        
        # 创建法律知识表 FULLTEXT 索引
        try:
            result = db.session.execute(text("SHOW INDEX FROM legal_knowledge WHERE Index_type = 'FULLTEXT'"))
            existing_indexes = [row[2] for row in result.fetchall()]
            
            if not existing_indexes:
                db.session.execute(text("""
                    CREATE FULLTEXT INDEX idx_legal_knowledge_fulltext 
                    ON legal_knowledge (title, content) 
                    WITH PARSER ngram
                """))
                db.session.commit()
                print('  - legal_knowledge 表 FULLTEXT 索引创建成功')
            else:
                print(f'  - legal_knowledge 表 FULLTEXT 索引已存在: {existing_indexes}')
        except Exception as e:
            db.session.rollback()
            print(f'  - legal_knowledge 表 FULLTEXT 索引创建跳过: {str(e)[:80]}')
        
        # ========== 创建 AI 聊天记录表 ==========
        print('正在创建 AI 聊天记录表...')
        try:
            result = db.session.execute(text("SHOW TABLES LIKE 'ai_chat_record'"))
            if not result.fetchone():
                db.session.execute(text("""
                    CREATE TABLE ai_chat_record (
                        id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
                        user_id INT NOT NULL COMMENT '对话所属用户ID',
                        role VARCHAR(10) NOT NULL COMMENT '消息角色 user用户 / ai助手',
                        content TEXT NOT NULL COMMENT '对话文本',
                        create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '对话创建时间',
                        INDEX idx_user_id (user_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='AI聊天记录表'
                """))
                db.session.commit()
                print('  - AI 聊天记录表创建成功')
            else:
                print('  - AI 聊天记录表已存在，跳过')
        except Exception as e:
            db.session.rollback()
            print(f'  - AI 聊天记录表创建跳过: {str(e)[:80]}')
        
        # ========== 用户账号 ==========
        # 测试账号身份区分（与前端登录选择项一一对应）：
        #   admin    - 平台管理员（is_audit=1，已审核）
        #   lawyer1  - 执业律师（is_audit=1，已审核）
        #   user1    - 普通用户（is_audit=1，已审核）
        # 密码统一为：123456
        print('正在插入用户账号...')

        # 普通用户 user1
        if not User.query.filter_by(username='user1').first():
            user1 = User(
                username='user1',
                role='user',
                phone='13800138001',
                email='user1@example.com',
                is_audit=1
            )
            user1.set_password('123456')
            db.session.add(user1)
            print('  - 用户 user1 创建完成')
        else:
            print('  - 用户 user1 已存在，跳过')

        # 律师账号 lawyer1
        lawyer1 = None
        if not User.query.filter_by(username='lawyer1').first():
            lawyer1 = User(
                username='lawyer1',
                role='lawyer',
                phone='13800138002',
                email='lawyer1@example.com',
                is_audit=1
            )
            lawyer1.set_password('123456')
            db.session.add(lawyer1)
            db.session.flush()
            print('  - 用户 lawyer1 创建完成')
        else:
            lawyer1 = User.query.filter_by(username='lawyer1').first()
            print('  - 用户 lawyer1 已存在，跳过')

        # 管理员 admin
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                role='admin',
                phone='13800138000',
                email='admin@example.com',
                is_audit=1
            )
            admin.set_password('123456')
            db.session.add(admin)
            print('  - 用户 admin 创建完成')
        else:
            print('  - 用户 admin 已存在，跳过')

        # ========== 律师用户账号 ==========
        # 律师账号与真实姓名对应，方便登录识别
        lawyer_users = [
            {'username': 'wanghao', 'phone': '13800138003', 'email': 'wanghao@example.com'},
            {'username': 'lixue', 'phone': '13800138004', 'email': 'lixue@example.com'},
            {'username': 'chenfeng', 'phone': '13800138005', 'email': 'chenfeng@example.com'},
            {'username': 'liuwen', 'phone': '13800138006', 'email': 'liuwen@example.com'},
            {'username': 'zhoujianming', 'phone': '13800138007', 'email': 'zhoujianming@example.com'},
            # 刑事辩护新增4位
            {'username': 'wuzhenyu', 'phone': '13800138010', 'email': 'wuzhenyu@example.com'},
            {'username': 'sunhaoran', 'phone': '13800138011', 'email': 'sunhaoran@example.com'},
            {'username': 'zhaokai', 'phone': '13800138012', 'email': 'zhaokai@example.com'},
            {'username': 'xubowen', 'phone': '13800138013', 'email': 'xubowen@example.com'},
            # 合同纠纷新增4位
            {'username': 'fangsiyuan', 'phone': '13800138020', 'email': 'fangsiyuan@example.com'},
            {'username': 'gulin', 'phone': '13800138021', 'email': 'gulin@example.com'},
            {'username': 'jiangze', 'phone': '13800138022', 'email': 'jiangze@example.com'},
            {'username': 'suqing', 'phone': '13800138023', 'email': 'suqing@example.com'},
            # 房产工程新增4位
            {'username': 'chengweiguo', 'phone': '13800138030', 'email': 'chengweiguo@example.com'},
            {'username': 'taojing', 'phone': '13800138031', 'email': 'taojing@example.com'},
            {'username': 'majianjun', 'phone': '13800138032', 'email': 'majianjun@example.com'},
            {'username': 'wenya', 'phone': '13800138033', 'email': 'wenya@example.com'},
            # 婚姻家事新增4位
            {'username': 'linmeiqi', 'phone': '13800138040', 'email': 'linmeiqi@example.com'},
            {'username': 'yaofang', 'phone': '13800138041', 'email': 'yaofang@example.com'},
            {'username': 'gaohui', 'phone': '13800138042', 'email': 'gaohui@example.com'},
            {'username': 'hejianing', 'phone': '13800138043', 'email': 'hejianing@example.com'},
            # 劳动工伤纠纷新增4位
            {'username': 'dengjun', 'phone': '13800138050', 'email': 'dengjun@example.com'},
            {'username': 'pengli', 'phone': '13800138051', 'email': 'pengli@example.com'},
            {'username': 'qinfeng', 'phone': '13800138052', 'email': 'qinfeng@example.com'},
            {'username': 'yuanxiaoyan', 'phone': '13800138053', 'email': 'yuanxiaoyan@example.com'},
            # 知识产权新增4位
            {'username': 'luobing', 'phone': '13800138060', 'email': 'luobing@example.com'},
            {'username': 'hanchen', 'phone': '13800138061', 'email': 'hanchen@example.com'},
            {'username': 'shiyutong', 'phone': '13800138062', 'email': 'shiyutong@example.com'},
            {'username': 'cuizhe', 'phone': '13800138063', 'email': 'cuizhe@example.com'},
            # 交通事故纠纷5位
            {'username': 'duanpengcheng', 'phone': '13800138070', 'email': 'duanpengcheng@example.com'},
            {'username': 'fanli', 'phone': '13800138071', 'email': 'fanli@example.com'},
            {'username': 'gemingyuan', 'phone': '13800138072', 'email': 'gemingyuan@example.com'},
            {'username': 'hansiyao', 'phone': '13800138073', 'email': 'hansiyao@example.com'},
            {'username': 'jiangtao', 'phone': '13800138074', 'email': 'jiangtao@example.com'},
            # 企业法律顾问5位
            {'username': 'muzhenbang', 'phone': '13800138080', 'email': 'muzhenbang@example.com'},
            {'username': 'niruoxi', 'phone': '13800138081', 'email': 'niruoxi@example.com'},
            {'username': 'ouyangbin', 'phone': '13800138082', 'email': 'ouyangbin@example.com'},
            {'username': 'pangjiayi', 'phone': '13800138083', 'email': 'pangjiayi@example.com'},
            {'username': 'qiuzeyu', 'phone': '13800138084', 'email': 'qiuzeyu@example.com'},
        ]

        for lawyer_info in lawyer_users:
            if not User.query.filter_by(username=lawyer_info['username']).first():
                lawyer_user = User(
                    username=lawyer_info['username'],
                    role='lawyer',
                    phone=lawyer_info['phone'],
                    email=lawyer_info['email'],
                    is_audit=1
                )
                lawyer_user.set_password('123456')
                db.session.add(lawyer_user)
                print(f"  - 律师用户 {lawyer_info['username']} 创建完成")
            else:
                print(f"  - 律师用户 {lawyer_info['username']} 已存在，跳过")

        # ========== 律师详情 6位律师 ==========
        print('正在插入律师详情...')

        # 律师数据列表（用户名与真实姓名对应）
        lawyers_data = [
            {
                'username': 'lawyer1',
                'real_name': '张明',
                'license_number': '13601202010123456',
                'practice_field': '合同纠纷',
                'practice_years': 5,
                'firm_name': '江西南昌XX律师事务所',
                'introduction': '擅长民商事合同纠纷、企业法律顾问服务，执业以来办理各类买卖合同、借款合同、服务合同案件，为小微企业规避合同法律风险。',
                'rating': 4.8,
                'case_count': 126
            },
            {
                'username': 'wanghao',
                'real_name': '王浩',
                'license_number': '13601202010234567',
                'practice_field': '劳动工伤纠纷',
                'practice_years': 7,
                'firm_name': '江西赣兴劳动法律事务所',
                'introduction': '专注劳动仲裁、工伤认定、经济补偿金、拖欠工资维权，累计处理劳动争议案件400余件，擅长企业劳动合规风控，多次为劳动者争取足额赔偿。',
                'rating': 4.6,
                'case_count': 156
            },
            {
                'username': 'lixue',
                'real_name': '李雪',
                'license_number': '13601202010345678',
                'practice_field': '婚姻家事',
                'practice_years': 9,
                'firm_name': '江西家和律师事务所',
                'introduction': '专攻离婚诉讼、抚养权分割、夫妻共同财产分割、彩礼纠纷、遗产继承，擅长温和调解化解家庭矛盾，兼顾当事人情感与财产权益。',
                'rating': 4.7,
                'case_count': 203
            },
            {
                'username': 'chenfeng',
                'real_name': '陈峰',
                'license_number': '13601202010456789',
                'practice_field': '刑事辩护',
                'practice_years': 12,
                'firm_name': '江西锦程刑事法律中心',
                'introduction': '专注刑事案件侦查、审查起诉、庭审全阶段辩护，覆盖故意伤害、诈骗、交通肇事、经济犯罪，多次办理取保候审、不起诉案件。',
                'rating': 4.9,
                'case_count': 312
            },
            {
                'username': 'liuwen',
                'real_name': '刘雯',
                'license_number': '13601202010567890',
                'practice_field': '知识产权',
                'practice_years': 6,
                'firm_name': '南昌知恒知识产权律所',
                'introduction': '处理商标、著作权、专利侵权纠纷，电商平台打假、文创版权维权，服务多家本地中小企业，擅长知识产权诉讼与合规布局。',
                'rating': 4.5,
                'case_count': 89
            },
            {
                'username': 'zhoujianming',
                'real_name': '周建明',
                'license_number': '13601202010678901',
                'practice_field': '房产工程',
                'practice_years': 15,
                'firm_name': '江西恒筑建设工程律所',
                'introduction': '擅长商品房买卖纠纷、二手房违约、建筑工程款拖欠、工程质量维权，深耕房产与建工领域，熟悉不动产登记与工程诉讼流程。',
                'rating': 4.8,
                'case_count': 267
            },
            # 刑事辩护新增4位
            {
                'username': 'wuzhenyu',
                'real_name': '吴振宇',
                'license_number': '13601202010700001',
                'practice_field': '刑事辩护',
                'practice_years': 10,
                'firm_name': '江西天信刑事律师事务所',
                'introduction': '专注网络犯罪、非法集资、寻衅滋事类刑事案件，擅长侦查阶段取保候审，成功办理多起不起诉、缓刑案件。',
                'rating': 4.7,
                'case_count': 180
            },
            {
                'username': 'sunhaoran',
                'real_name': '孙浩然',
                'license_number': '13601202010700002',
                'practice_field': '刑事辩护',
                'practice_years': 14,
                'firm_name': '江西正义刑辩法律中心',
                'introduction': '主攻经济犯罪、职务侵占、贪污贿赂案件，熟悉检察院、法院办案流程，擅长梳理案卷证据争取从轻量刑。',
                'rating': 4.8,
                'case_count': 245
            },
            {
                'username': 'zhaokai',
                'real_name': '赵凯',
                'license_number': '13601202010700003',
                'practice_field': '刑事辩护',
                'practice_years': 8,
                'firm_name': '南昌恒达刑事法律事务所',
                'introduction': '专注交通肇事、故意伤害、毒品类刑事案子，兼顾被害人刑事附带民事赔偿代理，平衡双方合法权益。',
                'rating': 4.6,
                'case_count': 132
            },
            {
                'username': 'xubowen',
                'real_name': '徐博文',
                'license_number': '13601202010700004',
                'practice_field': '刑事辩护',
                'practice_years': 16,
                'firm_name': '江西众合刑辩联盟律所',
                'introduction': '深耕涉黑涉恶、金融诈骗刑事案件，曾处理多起重大疑难刑事再审案件，具备丰富庭审辩护经验。',
                'rating': 4.9,
                'case_count': 320
            },
            # 合同纠纷新增4位
            {
                'username': 'fangsiyuan',
                'real_name': '方思远',
                'license_number': '13601202010800001',
                'practice_field': '合同纠纷',
                'practice_years': 11,
                'firm_name': '江西恒信商事律师事务所',
                'introduction': '专注工程合同、供货买卖合同、加盟特许经营合同纠纷，擅长为企业规避合同违约风险，处理货款拖欠诉讼。',
                'rating': 4.7,
                'case_count': 198
            },
            {
                'username': 'gulin',
                'real_name': '顾琳',
                'license_number': '13601202010800002',
                'practice_field': '合同纠纷',
                'practice_years': 7,
                'firm_name': '南昌合信民商律所',
                'introduction': '主攻民间借贷、房屋租赁合同、服务类合同纠纷，擅长调解协商，减少当事人诉讼时间成本。',
                'rating': 4.5,
                'case_count': 105
            },
            {
                'username': 'jiangze',
                'real_name': '江泽',
                'license_number': '13601202010800003',
                'practice_field': '合同纠纷',
                'practice_years': 13,
                'firm_name': '江西立信企业法务律所',
                'introduction': '擅长股权合作协议、合伙经营合同、设备采购合同争议，常年担任中小企业常年法律顾问。',
                'rating': 4.8,
                'case_count': 234
            },
            {
                'username': 'suqing',
                'real_name': '苏晴',
                'license_number': '13601202010800004',
                'practice_field': '合同纠纷',
                'practice_years': 9,
                'firm_name': '南昌万和合同法律工作室',
                'introduction': '处理直播经纪合同、自媒体合作协议、装修施工合同纠纷，熟悉新媒体行业各类合同潜规则与维权要点。',
                'rating': 4.6,
                'case_count': 145
            },
            # 房产工程新增4位
            {
                'username': 'chengweiguo',
                'real_name': '程卫国',
                'license_number': '13601202010900001',
                'practice_field': '房产工程',
                'practice_years': 17,
                'firm_name': '江西安居房产法律事务所',
                'introduction': '擅长商品房烂尾、开发商违约交房、公摊面积虚假宣传维权，深耕商品房买卖纠纷十余年。',
                'rating': 4.9,
                'case_count': 356
            },
            {
                'username': 'taojing',
                'real_name': '陶静',
                'license_number': '13601202010900002',
                'practice_field': '房产工程',
                'practice_years': 12,
                'firm_name': '南昌筑诚建工律师所',
                'introduction': '专注建筑工程款结算、劳务分包合同、工程质量缺陷索赔，为施工方、发包方双向提供法律服务。',
                'rating': 4.7,
                'case_count': 210
            },
            {
                'username': 'majianjun',
                'real_name': '马建军',
                'license_number': '13601202010900003',
                'practice_field': '房产工程',
                'practice_years': 10,
                'firm_name': '江西宏远不动产律所',
                'introduction': '处理二手房阴阳合同、房产抵押纠纷、安置房买卖争议，熟悉不动产登记过户全流程法律风险。',
                'rating': 4.6,
                'case_count': 178
            },
            {
                'username': 'wenya',
                'real_name': '温雅',
                'license_number': '13601202010900004',
                'practice_field': '房产工程',
                'practice_years': 6,
                'firm_name': '南昌家和建工法律服务中心',
                'introduction': '专攻物业合同纠纷、小区公共收益维权、装修工程违约，擅长业主集体维权诉讼。',
                'rating': 4.5,
                'case_count': 87
            },
            # 婚姻家事新增4位
            {
                'username': 'linmeiqi',
                'real_name': '林美琪',
                'license_number': '13601202011000001',
                'practice_field': '婚姻家事',
                'practice_years': 8,
                'firm_name': '江西暖心家事律师事务所',
                'introduction': '专注涉外离婚、子女抚养权争夺、婚内财产公证，擅长温和调解，最大程度保护未成年人权益。',
                'rating': 4.6,
                'case_count': 134
            },
            {
                'username': 'yaofang',
                'real_name': '姚芳',
                'license_number': '13601202011000002',
                'practice_field': '婚姻家事',
                'practice_years': 11,
                'firm_name': '南昌家和缘婚姻法律中心',
                'introduction': '主攻婚前财产分割、彩礼返还、遗嘱继承、隔代抚养纠纷，擅长梳理隐匿夫妻共同财产。',
                'rating': 4.8,
                'case_count': 198
            },
            {
                'username': 'gaohui',
                'real_name': '高慧',
                'license_number': '13601202011000003',
                'practice_field': '婚姻家事',
                'practice_years': 13,
                'firm_name': '江西仁合家事律所',
                'introduction': '处理同居财产分割、养老赡养纠纷、遗产代位继承，兼顾家事案件情感疏导与法律维权。',
                'rating': 4.7,
                'case_count': 223
            },
            {
                'username': 'hejianing',
                'real_name': '贺佳宁',
                'license_number': '13601202011000004',
                'practice_field': '婚姻家事',
                'practice_years': 5,
                'firm_name': '南昌清禾婚姻家事工作室',
                'introduction': '专注家暴维权、离婚损害赔偿、变更抚养权诉讼，熟悉人身安全保护令申请流程。',
                'rating': 4.4,
                'case_count': 72
            },
            # 劳动工伤纠纷新增4位
            {
                'username': 'dengjun',
                'real_name': '邓军',
                'license_number': '13601202011100001',
                'practice_field': '劳动工伤纠纷',
                'practice_years': 9,
                'firm_name': '江西劳工无忧劳动律所',
                'introduction': '专注企业违法辞退、未签劳动合同双倍工资、高温补贴、加班费追索，批量处理劳动者集体维权。',
                'rating': 4.7,
                'case_count': 167
            },
            {
                'username': 'pengli',
                'real_name': '彭丽',
                'license_number': '13601202011100002',
                'practice_field': '劳动工伤纠纷',
                'practice_years': 12,
                'firm_name': '南昌安诚工伤法律事务所',
                'introduction': '主攻工伤认定、劳动能力等级鉴定、工亡赔偿、职业病维权，全程代办工伤仲裁、诉讼流程。',
                'rating': 4.8,
                'case_count': 234
            },
            {
                'username': 'qinfeng',
                'real_name': '秦峰',
                'license_number': '13601202011100003',
                'practice_field': '劳动工伤纠纷',
                'practice_years': 7,
                'firm_name': '江西恒劳人力资源法律中心',
                'introduction': '处理灵活用工、劳务派遣、竞业限制违约纠纷，兼顾企业劳动合规风控与劳动者维权。',
                'rating': 4.5,
                'case_count': 112
            },
            {
                'username': 'yuanxiaoyan',
                'real_name': '袁晓燕',
                'license_number': '13601202011100004',
                'practice_field': '劳动工伤纠纷',
                'practice_years': 10,
                'firm_name': '南昌众信劳动维权律所',
                'introduction': '擅长女职工三期保护、拖欠年终奖、绩效克扣维权，擅长调解化解劳资矛盾，快速拿到赔偿款。',
                'rating': 4.6,
                'case_count': 156
            },
            # 知识产权新增4位
            {
                'username': 'luobing',
                'real_name': '骆冰',
                'license_number': '13601202011200001',
                'practice_field': '知识产权',
                'practice_years': 11,
                'firm_name': '江西卓信知产律师事务所',
                'introduction': '专注商标异议、商标侵权打假、品牌授权合同，服务本地餐饮、服装连锁品牌维权。',
                'rating': 4.7,
                'case_count': 189
            },
            {
                'username': 'hanchen',
                'real_name': '韩辰',
                'license_number': '13601202011200002',
                'practice_field': '知识产权',
                'practice_years': 14,
                'firm_name': '南昌科创专利法律中心',
                'introduction': '主攻发明专利、实用新型专利侵权诉讼，擅长专利无效抗辩，对接高新企业知识产权布局。',
                'rating': 4.8,
                'case_count': 245
            },
            {
                'username': 'shiyutong',
                'real_name': '石雨桐',
                'license_number': '13601202011200003',
                'practice_field': '知识产权',
                'practice_years': 8,
                'firm_name': '江西文创版权律所',
                'introduction': '处理短视频、图文、音乐著作权侵权，MCN机构版权合作纠纷，电商平台图文打假。',
                'rating': 4.6,
                'case_count': 132
            },
            {
                'username': 'cuizhe',
                'real_name': '崔哲',
                'license_number': '13601202011200004',
                'practice_field': '知识产权',
                'practice_years': 6,
                'firm_name': '南昌恒知知识产权工作室',
                'introduction': '专注软件著作权、域名争议、不正当竞争案件，擅长中小文创企业低成本知识产权维权方案。',
                'rating': 4.5,
                'case_count': 91
            },
            # 交通事故纠纷5位
            {
                'username': 'duanpengcheng',
                'real_name': '段鹏程',
                'license_number': '13601202011300001',
                'practice_field': '交通事故纠纷',
                'practice_years': 11,
                'firm_name': '南昌途安交通法律事务所',
                'introduction': '专注机动车交通事故责任划分、交强险理赔、伤残等级鉴定赔偿，处理电动车、网约车、货运车辆各类交通人损案件，多次为伤者争取足额伤残赔偿金。',
                'rating': 4.8,
                'case_count': 267
            },
            {
                'username': 'fanli',
                'real_name': '樊莉',
                'license_number': '13601202011300002',
                'practice_field': '交通事故纠纷',
                'practice_years': 8,
                'firm_name': '江西交顺法律服务中心',
                'introduction': '专攻交通事故逃逸、主次责划分、保险拒赔维权，擅长调解保险公司理赔纠纷，减少当事人诉讼周期。',
                'rating': 4.6,
                'case_count': 145
            },
            {
                'username': 'gemingyuan',
                'real_name': '葛明远',
                'license_number': '13601202011300003',
                'practice_field': '交通事故纠纷',
                'practice_years': 15,
                'firm_name': '江西恒通交通律师所',
                'introduction': '处理重大交通事故死亡赔偿、多人受伤连带责任案件，熟悉交警队事故认定书复核流程，擅长推翻不合理责任划分。',
                'rating': 4.9,
                'case_count': 312
            },
            {
                'username': 'hansiyao',
                'real_name': '韩思瑶',
                'license_number': '13601202011300004',
                'practice_field': '交通事故纠纷',
                'practice_years': 6,
                'firm_name': '南昌平安交通法务工作室',
                'introduction': '聚焦非机动车交通事故、上下班通勤工伤与交通双重赔偿，兼顾伤者医疗费用垫付维权。',
                'rating': 4.5,
                'case_count': 78
            },
            {
                'username': 'jiangtao',
                'real_name': '江涛',
                'license_number': '13601202011300005',
                'practice_field': '交通事故纠纷',
                'practice_years': 10,
                'firm_name': '江西途盛交通法律联盟',
                'introduction': '擅长营运货车、客运大巴交通事故纠纷，处理车辆停运损失、车辆报废定损理赔类案件。',
                'rating': 4.7,
                'case_count': 189
            },
            # 企业法律顾问5位
            {
                'username': 'muzhenbang',
                'real_name': '穆振邦',
                'license_number': '13601202011400001',
                'practice_field': '企业法律顾问',
                'practice_years': 16,
                'firm_name': '江西企盛商事律师事务所',
                'introduction': '常年服务生产制造、商贸中小企业，擅长公司章程修订、员工合规风控、股权架构设计、企业投融资法律咨询。',
                'rating': 4.9,
                'case_count': 345
            },
            {
                'username': 'niruoxi',
                'real_name': '倪若曦',
                'license_number': '13601202011400002',
                'practice_field': '企业法律顾问',
                'practice_years': 12,
                'firm_name': '南昌恒企法务服务中心',
                'introduction': '主攻电商、新媒体小微企业法律顾问，处理主播经纪协议、平台合规、商家维权、劳动人事全套企业制度搭建。',
                'rating': 4.7,
                'case_count': 223
            },
            {
                'username': 'ouyangbin',
                'real_name': '欧阳彬',
                'license_number': '13601202011400003',
                'practice_field': '企业法律顾问',
                'practice_years': 9,
                'firm_name': '江西汇邦企业法律事务所',
                'introduction': '专注合伙企业、个体工商户合规管理，擅长欠款催收、合作合同审核、企业债务风险隔离方案制定。',
                'rating': 4.6,
                'case_count': 156
            },
            {
                'username': 'pangjiayi',
                'real_name': '庞嘉怡',
                'license_number': '13601202011400004',
                'practice_field': '企业法律顾问',
                'practice_years': 7,
                'firm_name': '南昌科创企业法务律所',
                'introduction': '面向初创科技公司提供常年法律顾问，对接知识产权、项目合作、融资协议全套法律审核服务。',
                'rating': 4.5,
                'case_count': 102
            },
            {
                'username': 'qiuzeyu',
                'real_name': '邱泽宇',
                'license_number': '13601202011400005',
                'practice_field': '企业法律顾问',
                'practice_years': 13,
                'firm_name': '江西企信合规法律中心',
                'introduction': '擅长企业破产清算、债权债务梳理、股东分红纠纷，服务本地多家建材、餐饮连锁品牌常年法务。',
                'rating': 4.8,
                'case_count': 267
            }
        ]

        # 创建或更新律师档案
        for lawyer_data in lawyers_data:
            username = lawyer_data.pop('username')
            user = User.query.filter_by(username=username).first()

            if user:
                # 检查是否已有律师档案（按 user_id）
                existing_profile = LawyerProfile.query.filter_by(user_id=user.id).first()
                if not existing_profile:
                    # 再按 license_number 查找（可能 user_id 变了但档案还在）
                    existing_profile = LawyerProfile.query.filter_by(
                        license_number=lawyer_data['license_number']
                    ).first()
                if existing_profile:
                    # 更新现有档案
                    existing_profile.user_id = user.id
                    existing_profile.real_name = lawyer_data['real_name']
                    existing_profile.license_number = lawyer_data['license_number']
                    existing_profile.practice_field = lawyer_data['practice_field']
                    existing_profile.practice_years = lawyer_data['practice_years']
                    existing_profile.firm_name = lawyer_data['firm_name']
                    existing_profile.region = lawyer_data.get('region', '南昌')
                    existing_profile.introduction = lawyer_data['introduction']
                    existing_profile.rating = lawyer_data['rating']
                    existing_profile.case_count = lawyer_data['case_count']
                    print(f'  - 律师 {lawyer_data["real_name"]} 档案更新完成')
                else:
                    # 创建新档案
                    lawyer_profile = LawyerProfile(user_id=user.id, **lawyer_data)
                    db.session.add(lawyer_profile)
                    print(f'  - 律师 {lawyer_data["real_name"]} 档案创建完成')
            else:
                print(f'  - 用户 {username} 不存在，跳过')

        # ========== 法律判例 20条 ==========
        print('正在插入法律判例...')

        legal_cases_data = [
            # 合同纠纷类 4条
            {
                'case_number': '(2021)沪01民终1234号',
                'title': '某公司与员工劳动合同纠纷案',
                'case_type': '合同纠纷',
                'court': '上海市第一中级人民法院',
                'judgment_date': date(2021, 6, 15),
                'facts': '原告某公司因被告员工违反保密协议，向法院提起诉讼。被告在离职后泄露公司商业秘密，给原告造成重大经济损失。原告请求法院判令被告停止侵权、赔偿经济损失及合理支出。被告辩称其行为不构成侵权，双方签订的保密协议条款显失公平。法院经审理查明，被告确实存在泄露商业秘密的行为，双方签订的保密协议合法有效。',
                'judgment': '法院认定被告违反保密协议，判决被告赔偿原告经济损失50万元，并承担相应法律责任。',
                'legal_basis': '《中华人民共和国劳动合同法》第二十三条、第二十四条，《反不正当竞争法》第九条'
            },
            {
                'case_number': '(2022)粤03民终5678号',
                'title': '买卖合同货款纠纷案',
                'case_type': '合同纠纷',
                'court': '广东省深圳市中级人民法院',
                'judgment_date': date(2022, 3, 20),
                'facts': '上诉人某建材公司与被上诉人某建筑公司签订钢材买卖合同，约定上诉人向被上诉人供应钢材，合同金额500万元。合同签订后，上诉人按约交付了全部钢材，但被上诉人仅支付了300万元货款，剩余200万元经多次催告仍未支付。上诉人遂提起诉讼，要求被上诉人支付剩余货款及逾期付款违约金。',
                'judgment': '法院判决被上诉人支付上诉人剩余货款200万元及逾期付款违约金15万元。',
                'legal_basis': '《中华人民共和国民法典》第五百零九条、第五百七十七条、第五百八十五条'
            },
            {
                'case_number': '(2021)苏01民终8901号',
                'title': '借款合同纠纷案',
                'case_type': '合同纠纷',
                'court': '江苏省南京市中级人民法院',
                'judgment_date': date(2021, 9, 8),
                'facts': '原告李某与被告王某签订借款合同，约定被告向原告借款30万元，期限一年，年利率12%。借款到期后，被告未按约定归还本金及利息。原告多次催收无果后向法院起诉，要求被告归还借款本金30万元、利息36000元及逾期利息。被告辩称借款已部分偿还，但未能提供相应证据证明。',
                'judgment': '法院支持原告全部诉讼请求，判决被告归还借款本金30万元、利息36000元及逾期利息。',
                'legal_basis': '《中华人民共和国民法典》第六百六十七条、第六百七十九条、第六百八十条'
            },
            {
                'case_number': '(2022)浙01民终2345号',
                'title': '租赁合同纠纷案',
                'case_type': '合同纠纷',
                'court': '浙江省杭州市中级人民法院',
                'judgment_date': date(2022, 7, 12),
                'facts': '原告某商铺业主与被告某餐饮公司签订商铺租赁合同，约定租期五年，年租金80万元，按年支付。合同履行第三年，被告以经营困难为由拖欠租金累计达160万元。原告多次催收无果后通知被告解除合同并要求腾退房屋、支付欠租。被告拒绝腾退并继续经营至今。原告遂提起诉讼。',
                'judgment': '法院判决解除双方租赁合同，被告腾退房屋并支付拖欠租金160万元及相应违约金。',
                'legal_basis': '《中华人民共和国民法典》第七百二十一条、第七百二十二条、第七百二十三条'
            },
            # 劳动争议类 4条
            {
                'case_number': '(2021)京01民终1111号',
                'title': '工资拖欠劳动争议案',
                'case_type': '劳动争议',
                'court': '北京市第一中级人民法院',
                'judgment_date': date(2021, 4, 25),
                'facts': '刘某等20名劳动者在某公司工作期间，公司因经营困难连续拖欠工资5个月，金额共计80万元。劳动者多次向公司讨要工资，公司以资金周转困难为由拖延。劳动者向劳动仲裁委员会申请仲裁，要求公司支付拖欠工资。仲裁裁决支持劳动者请求后，公司不服向法院提起诉讼。',
                'judgment': '法院判决公司支付刘某等20名劳动者拖欠工资共计80万元。',
                'legal_basis': '《中华人民共和国劳动法》第五十条，《工资支付暂行规定》第七条'
            },
            {
                'case_number': '(2022)粤02民终2222号',
                'title': '违法解除劳动合同案',
                'case_type': '劳动争议',
                'court': '广东省广州市中级人民法院',
                'judgment_date': date(2022, 5, 18),
                'facts': '陈某在某公司担任部门经理，合同期限三年。合同履行满一年后，公司以组织架构调整、部门撤销为由单方解除劳动合同，未提前通知亦未支付经济补偿金。陈某认为公司违法解除劳动合同，向劳动仲裁委员会申请仲裁，要求公司支付违法解除赔偿金及代通知金。',
                'judgment': '法院认定公司系违法解除劳动合同，判决公司支付陈某违法解除赔偿金及代通知金共计15万元。',
                'legal_basis': '《中华人民共和国劳动合同法》第三十六条、第四十六条、第四十七条、第八十七条'
            },
            {
                'case_number': '(2021)川01民终3333号',
                'title': '工伤赔偿劳动争议案',
                'case_type': '劳动争议',
                'court': '四川省成都市中级人民法院',
                'judgment_date': date(2021, 11, 3),
                'facts': '周某在建筑工地施工时不慎从高处坠落受伤，经鉴定为工伤致残等级七级。周某所在建筑公司未为其缴纳工伤保险。周某向公司主张工伤保险待遇，公司以周某违规操作为由拒绝赔偿。周某向劳动仲裁委员会申请仲裁，后诉至法院。',
                'judgment': '法院判决建筑公司支付周某工伤保险待遇包括一次性伤残补助金、一次性工伤医疗补助金等共计35万元。',
                'legal_basis': '《工伤保险条例》第三十七条、第六十二条，《中华人民共和国社会保险法》第四十一条'
            },
            {
                'case_number': '(2022)苏01民终4444号',
                'title': '未签劳动合同双倍工资案',
                'case_type': '劳动争议',
                'court': '江苏省南京市中级人民法院',
                'judgment_date': date(2022, 8, 22),
                'facts': '张某于2020年3月入职某公司工作，双方未签订书面劳动合同。张某在职期间公司未为其缴纳社会保险。张某工作满一年后离职，向劳动仲裁委员会申请仲裁，要求公司支付未签订书面劳动合同的双倍工资差额及经济补偿金。',
                'judgment': '法院判决公司支付张某未签订书面劳动合同的双倍工资差额6万元及经济补偿金。',
                'legal_basis': '《中华人民共和国劳动合同法》第十条、第八十二条，《中华人民共和国劳动合同法实施条例》第六条'
            },
            # 婚姻家庭类 4条
            {
                'case_number': '(2021)沪02民终5555号',
                'title': '离婚财产分割纠纷案',
                'case_type': '婚姻家庭',
                'court': '上海市第二中级人民法院',
                'judgment_date': date(2021, 5, 30),
                'facts': '原告王某与被告李某结婚十年，婚后共同购置房产两套、存款80万元。李某与他人同居导致夫妻感情破裂。王某起诉离婚并要求分割夫妻共同财产。李某同意离婚但主张房产按出资比例分割，存款应均分。双方对财产分割存在重大分歧。',
                'judgment': '法院判决准予离婚，共同财产综合考虑照顾女方权益及无过错方原则进行分割，房产和存款共计180万元由双方平均分割。',
                'legal_basis': '《中华人民共和国民法典》第一千零六十二条、第一千零八十七条，《最高人民法院关于适用〈中华人民共和国民法典〉婚姻家庭编的解释（一）》'
            },
            {
                'case_number': '(2022)京03民终6666号',
                'title': '子女抚养权纠纷案',
                'case_type': '婚姻家庭',
                'court': '北京市第三中级人民法院',
                'judgment_date': date(2022, 2, 14),
                'facts': '原告赵某与被告孙某婚后育有一子赵小某，现年6岁。双方因感情破裂同意离婚，但对子女抚养权归属存在争议。原告主张其工作稳定、收入较高，能为子女提供更好的生活条件。被告主张子女一直随其生活，由其父母帮忙照顾，更有利于子女成长。',
                'judgment': '法院从有利于子女身心健康、保障子女合法权益出发，结合双方抚养条件，判决子女抚养权归被告，原告每月支付抚养费3000元。',
                'legal_basis': '《中华人民共和国民法典》第一千零八十四条、第一千零八十五条，《最高人民法院关于人民法院审理离婚案件处理子女抚养问题的若干具体意见》'
            },
            {
                'case_number': '(2021)粤01民终7777号',
                'title': '彩礼返还纠纷案',
                'case_type': '婚姻家庭',
                'court': '广东省广州市中级人民法院',
                'judgment_date': date(2021, 10, 8),
                'facts': '原告陈某与被告周某经人介绍相识后订婚，陈某给付周某彩礼18万元及金饰价值3万元。双方未办理结婚登记即开始共同生活。共同生活期间双方因性格不合产生矛盾，周某回娘家居住至今。陈某起诉要求周某返还彩礼及金饰。',
                'judgment': '法院综合考虑双方共同生活时间、彩礼数额等因素，判决周某返还彩礼10万元及金饰。',
                'legal_basis': '《最高人民法院关于适用〈中华人民共和国民法典〉婚姻家庭编的解释（一）》第五条'
            },
            {
                'case_number': '(2022)浙01民终8888号',
                'title': '遗产继承纠纷案',
                'case_type': '婚姻家庭',
                'court': '浙江省杭州市中级人民法院',
                'judgment_date': date(2022, 4, 20),
                'facts': '被继承人张某死亡后留有房产、存款等遗产价值约200万元。张某生前育有二子一女，均为法定继承人。长子主张自己尽了主要赡养义务应多分遗产，次子主张自己生活困难应予照顾，女儿主张应平均分配。三继承人因遗产分割协商不成诉至法院。',
                'judgment': '法院根据各继承人履行赡养义务情况及生活状况，判决遗产由三继承人按比例分割，长子分得80万元，次子分得70万元，女儿分得50万元。',
                'legal_basis': '《中华人民共和国民法典》第一千一百二十三条、第一千一百三十条、第一千一百三十一条'
            },
            # 交通事故类 4条
            {
                'case_number': '(2021)京01民终9999号',
                'title': '机动车交通事故责任纠纷案',
                'case_type': '交通事故',
                'court': '北京市第一中级人民法院',
                'judgment_date': date(2021, 7, 6),
                'facts': '被告驾驶小轿车行驶中因违反交通规则与骑电动自行车的原告相撞，造成原告受伤、车辆损坏。交警认定被告负事故全部责任。原告伤情经鉴定构成十级伤残。原告起诉要求被告赔偿医疗费、残疾赔偿金、精神损害抚慰金等共计25万元。',
                'judgment': '法院判决被告赔偿原告医疗费、残疾赔偿金、精神损害抚慰金等共计22万元。',
                'legal_basis': '《中华人民共和国道路交通安全法》第七十六条，《最高人民法院关于审理人身损害赔偿案件适用法律若干问题的解释》'
            },
            {
                'case_number': '(2022)沪01民终1010号',
                'title': '交通事故主次责任划分案',
                'case_type': '交通事故',
                'court': '上海市第一中级人民法院',
                'judgment_date': date(2022, 6, 15),
                'facts': '原告驾驶小轿车与被告驾驶的货车相撞，造成原告受伤、车辆严重损坏。交警认定原告负主要责任，被告负次要责任。原告认为责任划分不当向法院提起诉讼。经查，原告存在闯红灯行为，被告存在超速行为。',
                'judgment': '法院维持交警部门的责任认定，判决被告按30%责任比例赔偿原告损失共计8万元。',
                'legal_basis': '《中华人民共和国道路交通安全法》第七十三条、第七十六条'
            },
            {
                'case_number': '(2021)粤03民终2020号',
                'title': '交强险保险理赔纠纷案',
                'case_type': '交通事故',
                'court': '广东省深圳市中级人民法院',
                'judgment_date': date(2021, 12, 28),
                'facts': '原告驾驶机动车与行人相撞造成行人死亡，交警认定原告负事故全部责任。保险公司以原告系无证驾驶为由拒绝在交强险范围内垫付抢救费用。死者家属要求保险公司在交强险责任限额内先行赔付。',
                'judgment': '法院判决保险公司在交强险责任限额内向死者家属赔付12万元，保险公司赔付后有权向原告追偿。',
                'legal_basis': '《机动车交通事故责任强制保险条例》第二十二条，《最高人民法院关于审理道路交通事故损害赔偿案件适用法律若干问题的解释》'
            },
            {
                'case_number': '(2022)川01民终3030号',
                'title': '网约车交通事故责任纠纷案',
                'case_type': '交通事故',
                'court': '四川省成都市中级人民法院',
                'judgment_date': date(2022, 9, 10),
                'facts': '被告作为网约车司机在接单运营过程中因操作不当与原告车辆相撞，造成两车受损、原告受伤。原告起诉要求被告及网约车平台公司承担赔偿责任。平台公司主张其仅为居间方，不应承担赔偿责任。',
                'judgment': '法院认定被告在从事网约车运营过程中发生事故，平台公司作为车辆管理人和利益分享者应承担连带赔偿责任，判决被告及平台公司连带赔偿原告损失15万元。',
                'legal_basis': '《中华人民共和国侵权责任法》第六条、第三十五条，《网络预约出租汽车经营服务管理暂行办法》'
            },
            # 刑事辩护类 4条
            {
                'case_number': '(2021)京01刑初123号',
                'title': '盗窃罪刑事案件',
                'case_type': '刑事辩护',
                'court': '北京市第一中级人民法院',
                'judgment_date': date(2021, 3, 15),
                'facts': '被告人李某在某商场盗窃手机三部，价值共计15000元。公安机关接报后通过监控视频将被告人抓获。被告人归案后如实供述了犯罪事实，认罪认罚，被盗手机已追回发还被害人。检察院以盗窃罪提起公诉。',
                'judgment': '法院认定被告人李某构成盗窃罪，鉴于其如实供述、赃物已追回，判处有期徒刑六个月，缓刑一年，并处罚金5000元。',
                'legal_basis': '《中华人民共和国刑法》第二百六十四条、第七十二条、第七十六条'
            },
            {
                'case_number': '(2022)沪01刑初456号',
                'title': '故意伤害罪刑事案件',
                'case_type': '刑事辩护',
                'court': '上海市第一中级人民法院',
                'judgment_date': date(2022, 5, 20),
                'facts': '被告人张某与被害人因琐事发生争执后互相殴打，张某用拳头击打被害人面部，致被害人鼻骨骨折构成轻伤二级。案发后被告人积极赔偿被害人损失并取得谅解。检察院以故意伤害罪提起公诉。',
                'judgment': '法院认定被告人张某构成故意伤害罪，鉴于其赔偿损失并取得谅解，判处有期徒刑八个月，缓刑一年。',
                'legal_basis': '《中华人民共和国刑法》第二百三十四条、第七十二条、第七十六条'
            },
            {
                'case_number': '(2021)粤01刑初789号',
                'title': '危险驾驶罪刑事案件',
                'case_type': '刑事辩护',
                'court': '广东省广州市中级人民法院',
                'judgment_date': date(2021, 8, 30),
                'facts': '被告人王某酒后驾驶机动车在道路上行驶，被执勤民警当场查获。经鉴定，被告人血液酒精含量为186mg/100ml，远超过醉驾标准80mg/100ml。检察院以危险驾驶罪提起公诉。被告人当庭认罪认罚。',
                'judgment': '法院认定被告人王某构成危险驾驶罪，判处拘役二个月，并处罚金5000元。',
                'legal_basis': '《中华人民共和国刑法》第一百三十三条之一、第四十二条、第四十三条、第五十二条'
            },
            {
                'case_number': '(2022)苏01刑初101号',
                'title': '诈骗罪刑事案件',
                'case_type': '刑事辩护',
                'court': '江苏省南京市中级人民法院',
                'judgment_date': date(2022, 11, 5),
                'facts': '被告人陈某虚构有内部渠道可以购买低价房的事实，以收取购房定金、首付款等名义骗取三名被害人共计120万元，所得款项用于个人挥霍。案发后公安机关追回部分赃款50万元。检察院以诈骗罪提起公诉。',
                'judgment': '法院认定被告人陈某构成诈骗罪，数额特别巨大，判处有期徒刑十二年，并处罚金20万元，责令退赔被害人损失70万元。',
                'legal_basis': '《中华人民共和国刑法》第二百六十六条、第五十二条、第五十三条、第六十四条'
            }
        ]

        for case_data in legal_cases_data:
            if not LegalCase.query.filter_by(case_number=case_data['case_number']).first():
                case = LegalCase(**case_data)
                db.session.add(case)
        print(f'  - 法律判例插入完成（{len(legal_cases_data)}条）')

        # ========== 法律知识库 20条 ==========
        print('正在插入法律知识库...')

        legal_knowledge_data = [
            {
                'title': '中华人民共和国民法典合同编通则若干问题的解释（一）',
                'category': '民法典',
                'content': '【发布机关】最高人民法院\n【发布日期】2023年12月29日\n【施行日期】2023年12月29日\n\n本解释共19条，对民法典合同编通则部分的适用范围、合同成立、合同效力、合同履行、合同保全、合同变更和转让、合同权利义务终止、违约责任等作出规定。\n\n重点内容：\n1. 明确以书面形式订立合同的情形，包括合同书、信件、电报、电传、传真等\n2. 规定悬赏广告具有法律约束力，完成悬赏行为的人享有报酬请求权\n3. 细化格式条款的认定标准，强调提供格式条款一方的提示和说明义务\n4. 明确预约合同的法律地位和违约责任\n5. 完善合同履行中的情势变更原则适用条件\n\n本解释对于统一合同纠纷案件裁判尺度、保护当事人合法权益具有重要意义。'
            },
            {
                'title': '中华人民共和国劳动法',
                'category': '劳动法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1994年7月5日\n【施行日期】1995年1月1日\n【最新修正】2018年12月29日\n\n劳动法是调整劳动关系以及与劳动关系密切联系的社会关系的法律规范总称，共分十三章一百零七条。\n\n主要内容包括：\n1. 劳动者的基本权利和义务：平等就业和选择职业的权利、取得劳动报酬的权利、休息休假的权利、获得劳动安全卫生保护的权利\n2. 就业促进：国家通过各种措施创造就业条件，扩大就业机会\n3. 劳动合同和集体合同：劳动合同的订立、履行、变更、解除和终止\n4. 工作时间和休息休假：每日工作时间不超过八小时，平均每周工作时间不超过四十四小时\n5. 工资：用人单位应当以货币形式按月支付给劳动者本人，不得克扣或者无故拖欠\n6. 劳动安全卫生：用人单位必须建立健全劳动安全卫生制度\n7. 女职工和未成年工特殊保护：禁止安排女职工从事矿山井下等禁忌劳动\n8. 职业培训：用人单位应当建立职业培训制度\n9. 社会保险和福利：用人单位和劳动者必须依法参加社会保险\n10. 劳动争议：劳动争议发生后，当事人可以协商、调解、仲裁或诉讼'
            },
            {
                'title': '中华人民共和国刑法修正案（十一）',
                'category': '刑法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2020年12月26日\n【施行日期】2021年3月1日\n\n刑法修正案（十一）共四十八条，对刑法进行了重要修改和补充。\n\n主要修改内容：\n1. 刑事责任年龄下调：已满十二周岁不满十四周岁的人，犯故意杀人、故意伤害罪，致人死亡或者以特别残忍手段致人重伤造成严重残疾，情节恶劣，经最高人民检察院核准追诉的，应当负刑事责任\n2. 新增罪名：\n   - 高空抛物罪（第291条之二）：从建筑物或者其他高空抛掷物品，情节严重的\n   - 催收非法债务罪（第293条之一）：使用暴力、胁迫方法，限制他人人身自由或者侵入他人住宅，恐吓、跟踪、骚扰他人催收非法债务的\n   - 冒名顶替罪（第280条之二）：盗用、冒用他人身份，顶替他人取得的高等学历教育入学资格、公务员录用资格、就业安置待遇的\n   - 妨害药品管理罪（第142条之一）：违反药品管理法规，足以严重危害人体健康的\n3. 加强对未成年人的保护：修改猥亵儿童罪，加重处罚情节\n4. 完善金融犯罪规定：修改洗钱罪、集资诈骗罪等\n5. 加大对知识产权的保护：提高侵犯商业秘密罪的法定刑'
            },
            {
                'title': '中华人民共和国民法典婚姻家庭编',
                'category': '婚姻法',
                'content': '【发布机关】全国人民代表大会\n【发布日期】2020年5月28日\n【施行日期】2021年1月1日\n\n婚姻家庭编共五章七十九条，包括一般规定、结婚、家庭关系、离婚、收养等内容。\n\n基本原则：\n1. 婚姻自由：结婚自由和离婚自由\n2. 一夫一妻：禁止重婚\n3. 男女平等：夫妻在婚姻家庭中地位平等\n4. 保护妇女、未成年人、老年人、残疾人的合法权益\n\n结婚条件：\n- 男女双方完全自愿\n- 男不得早于二十二周岁，女不得早于二十周岁\n- 直系血亲和三代以内的旁系血亲禁止结婚\n- 患有医学上认为不应当结婚的疾病的人禁止结婚\n\n夫妻财产制：\n- 夫妻共同财产：工资、奖金、劳务报酬；生产、经营、投资的收益；知识产权的收益；继承或者受赠的财产（本法第一千零六十三条第三项规定的除外）\n- 夫妻一方个人财产：一方的婚前财产；一方因受到人身损害获得的赔偿或者补偿；遗嘱或者赠与合同中确定只归一方的财产；一方专用的生活用品\n\n离婚条件：\n- 夫妻双方自愿离婚的，应当签订书面离婚协议，并亲自到婚姻登记机关申请离婚登记\n- 离婚冷静期：自婚姻登记机关收到离婚登记申请之日起三十日内，任何一方不愿意离婚的，可以向婚姻登记机关撤回离婚登记申请\n- 夫妻一方要求离婚的，可以由有关组织进行调解或者直接向人民法院提起离婚诉讼'
            },
            {
                'title': '中华人民共和国道路交通安全法',
                'category': '道路交通安全法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2003年10月28日\n【施行日期】2004年5月1日\n【最新修正】2021年4月29日\n\n道路交通安全法共分八章一百二十四条，是维护道路交通秩序、预防和减少交通事故、保护人身和财产安全的重要法律。\n\n主要内容：\n1. 车辆和驾驶人：机动车、非机动车登记制度；机动车驾驶人考试和驾驶证管理\n2. 道路通行条件：道路建设、交通信号、交通标志和标线\n3. 道路通行规定：机动车、非机动车、行人通行规则；超车、会车、掉头、倒车规则\n4. 交通事故处理：交通事故现场处理；交通事故责任认定；交通事故损害赔偿\n5. 法律责任：违反道路交通安全法律、法规的处罚规定\n\n重点规定：\n- 饮酒后驾驶机动车的，处暂扣六个月机动车驾驶证，并处一千元以上二千元以下罚款\n- 醉酒驾驶机动车的，由公安机关交通管理部门约束至酒醒，吊销机动车驾驶证，依法追究刑事责任；五年内不得重新取得机动车驾驶证\n- 发生交通事故后逃逸的，吊销机动车驾驶证，且终生不得重新取得机动车驾驶证\n- 机动车行经人行横道时，应当减速行驶；遇行人正在通过人行横道，应当停车让行'
            },
            {
                'title': '最高人民法院关于审理劳动争议案件适用法律问题的解释（一）',
                'category': '劳动法',
                'content': '【发布机关】最高人民法院\n【发布日期】2020年12月29日\n【施行日期】2021年1月1日\n\n本解释共五十四条，对劳动争议案件的受理范围、管辖、当事人、诉讼请求、举证责任、裁判标准等作出详细规定。\n\n重点内容：\n1. 劳动争议案件受理范围：包括劳动关系确认纠纷、劳动合同纠纷、社会保险纠纷等\n2. 管辖法院：劳动争议案件由用人单位所在地或者劳动合同履行地的基层人民法院管辖\n3. 当事人：用人单位和劳动者为当事人，劳务派遣单位和用工单位为共同当事人\n4. 举证责任：因用人单位作出开除、除名、辞退、解除劳动合同、减少劳动报酬、计算劳动者工作年限等决定而发生劳动争议的，由用人单位负举证责任\n5. 劳动关系认定：用人单位招用劳动者未订立书面劳动合同，但同时具备下列情形的，劳动关系成立：\n   - 用人单位和劳动者符合法律、法规规定的主体资格\n   - 用人单位依法制定的各项劳动规章制度适用于劳动者，劳动者受用人单位的劳动管理，从事用人单位安排的有报酬的劳动\n   - 劳动者提供的劳动是用人单位业务的组成部分\n6. 经济补偿金：符合法定情形的，用人单位应当向劳动者支付经济补偿\n7. 赔偿金：用人单位违法解除或者终止劳动合同的，应当依照经济补偿标准的二倍向劳动者支付赔偿金'
            },
            {
                'title': '中华人民共和国消费者权益保护法',
                'category': '消费者权益保护',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1993年10月31日\n【施行日期】1994年1月1日\n【最新修正】2013年10月25日\n\n消费者权益保护法共八章七十条，旨在保护消费者合法权益、维护社会经济秩序。\n\n消费者的权利：\n1. 安全保障权：消费者在购买、使用商品和接受服务时享有人身、财产安全不受损害的权利\n2. 知悉真情权：消费者享有知悉其购买、使用的商品或者接受的服务的真实情况的权利\n3. 自主选择权：消费者享有自主选择商品或者服务的权利\n4. 公平交易权：消费者在购买商品或者接受服务时，有权获得质量保障、价格合理、计量正确等公平交易条件\n5. 依法求偿权：消费者因购买、使用商品或者接受服务受到人身、财产损害的，享有依法获得赔偿的权利\n6. 结社权：消费者享有依法成立维护自身合法权益的社会组织的权利\n7. 获得知识权：消费者享有获得有关消费和消费者权益保护方面的知识的权利\n8. 受尊重权：消费者在购买、使用商品和接受服务时，享有人格尊严、民族风俗习惯得到尊重的权利\n9. 监督权：消费者享有对商品和服务以及保护消费者权益工作进行监督的权利\n\n七日无理由退货：经营者采用网络、电视、电话、邮购等方式销售商品，消费者有权自收到商品之日起七日内退货，且无需说明理由，但下列商品除外：\n- 消费者定作的\n- 鲜活易腐的\n- 在线下载或者消费者拆封的音像制品、计算机软件等数字化商品\n- 交付的报纸、期刊'
            },
            {
                'title': '中华人民共和国刑事诉讼法',
                'category': '刑法',
                'content': '【发布机关】全国人民代表大会\n【发布日期】1979年7月1日\n【施行日期】1980年1月1日\n【最新修正】2018年10月26日\n\n刑事诉讼法共分三编二十一章三百零八条，是规定刑事案件程序的法律。\n\n主要程序：\n1. 管辖：确定案件由哪个司法机关受理\n2. 回避：审判人员、检察人员、侦查人员与案件有利害关系时应当回避\n3. 辩护与代理：犯罪嫌疑人、被告人有权获得辩护\n4. 证据：可以用于证明案件事实的材料，都是证据\n5. 强制措施：拘传、取保候审、监视居住、拘留、逮捕\n6. 立案：公安机关或者人民检察院发现犯罪事实或者犯罪嫌疑人，应当按照管辖范围，立案侦查\n7. 侦查：公安机关、人民检察院在办理案件过程中，依照法律进行的专门调查工作和有关的强制性措施\n8. 起诉：人民检察院认为犯罪嫌疑人的犯罪事实已经查清，证据确实、充分，依法应当追究刑事责任的，应当作出起诉决定\n9. 审判：人民法院对案件进行审理和判决\n10. 执行：将生效判决、裁定所确定的内容付诸实施\n\n特别程序：\n- 未成年人刑事案件诉讼程序\n- 当事人和解的公诉案件诉讼程序\n- 犯罪嫌疑人、被告人逃匿、死亡案件违法所得的没收程序\n- 依法不负刑事责任的精神病人的强制医疗程序'
            },
            {
                'title': '最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（一）',
                'category': '婚姻法',
                'content': '【发布机关】最高人民法院\n【发布日期】2020年12月29日\n【施行日期】2021年1月1日\n\n本解释共九十一条，对婚姻家庭领域的实务问题作出详细规定。\n\n重点内容：\n1. 亲子关系确认：对亲子关系有异议且有正当理由的，父或者母可以向人民法院提起诉讼，请求确认或者否认亲子关系\n2. 探望权：离婚后，不直接抚养子女的父或者母，有探望子女的权利，另一方有协助的义务\n3. 离婚财产分割：夫妻共同财产由双方协议处理；协议不成的，由人民法院根据财产的具体情况，按照照顾子女、女方和无过错方权益的原则判决\n4. 离婚经济补偿：夫妻一方因抚育子女、照料老年人、协助另一方工作等负担较多义务的，离婚时有权向另一方请求补偿\n5. 离婚损害赔偿：有重婚、与他人同居、实施家庭暴力、虐待、遗弃家庭成员、有其他重大过错等情形导致离婚的，无过错方有权请求损害赔偿\n6. 彩礼返还：当事人请求返还按照习俗给付的彩礼的，如果查明属于以下情形，人民法院应当予以支持：\n   - 双方未办理结婚登记手续\n   - 双方办理结婚登记手续但确未共同生活\n   - 婚前给付并导致给付人生活困难\n7. 抚养费变更：抚养费的数额可以根据子女的实际需要、父母双方的负担能力和当地的实际生活水平确定'
            },
            {
                'title': '中华人民共和国社会保险法',
                'category': '劳动法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2010年10月28日\n【施行日期】2011年7月1日\n\n社会保险法共分十二章七十条，是建立社会保障制度的基本法律。\n\n五项社会保险制度：\n1. 基本养老保险：职工应当参加基本养老保险，由用人单位和职工共同缴纳基本养老保险费；无雇工的个体工商户、未在用人单位参加基本养老保险的非全日制从业人员以及其他灵活就业人员可以参加基本养老保险，由个人缴纳基本养老保险费\n2. 基本医疗保险：职工应当参加职工基本医疗保险，由用人单位和职工按照国家规定共同缴纳基本医疗保险费\n3. 工伤保险：职工应当参加工伤保险，由用人单位缴纳工伤保险费，职工不缴纳工伤保险费\n4. 失业保险：职工应当参加失业保险，由用人单位和职工按照国家规定共同缴纳失业保险费\n5. 生育保险：职工应当参加生育保险，由用人单位按照国家规定缴纳生育保险费，职工不缴纳生育保险费\n\n社会保险待遇：\n- 基本养老保险待遇：达到法定退休年龄时累计缴费满十五年的，按月领取基本养老金\n- 基本医疗保险待遇：符合基本医疗保险药品目录、诊疗项目、医疗服务设施标准以及急诊、抢救的医疗费用，按照国家规定从基本医疗保险基金中支付\n- 工伤保险待遇：职工因工作原因受到事故伤害或者患职业病，且经工伤认定的，享受工伤保险待遇\n- 失业保险待遇：失业人员符合下列条件的，从失业保险基金中领取失业保险金：\n  - 失业前用人单位和本人已经缴纳失业保险费满一年\n  - 非因本人意愿中断就业\n  - 已经进行失业登记，并有求职要求'
            },
            {
                'title': '中华人民共和国保险法',
                'category': '保险法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1995年6月30日\n【施行日期】1995年10月1日\n【最新修正】2015年4月24日\n\n保险法共分八章一百八十五条，是规范保险活动、保护保险活动当事人合法权益的法律。\n\n主要内容：\n1. 总则：保险活动应当遵循自愿、公平、诚实信用的原则\n2. 保险合同：包括人身保险合同和财产保险合同\n3. 保险公司：保险公司的设立、变更、解散和清算\n4. 保险经营规则：保险公司的业务范围、资金运用等\n5. 保险业的监督管理：国务院保险监督管理机构对保险业实施监督管理\n6. 保险代理人和保险经纪人：保险代理人是根据保险人的委托，向保险人收取佣金，并在保险人授权的范围内代为办理保险业务的机构或者个人\n7. 法律责任：违反保险法规定的法律责任\n\n保险合同的订立：\n- 投保人提出保险要求，经保险人同意承保，保险合同成立\n- 保险人应当及时向投保人签发保险单或者其他保险凭证\n- 订立保险合同，保险人就保险标的或者被保险人的有关情况提出询问的，投保人应当如实告知\n- 投保人故意或者因重大过失未履行前款规定的如实告知义务，足以影响保险人决定是否同意承保或者提高保险费率的，保险人有权解除合同'
            },
            {
                'title': '中华人民共和国商标法',
                'category': '知识产权法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1982年8月23日\n【施行日期】1983年3月1日\n【最新修正】2019年4月23日\n\n商标法共分八章七十八条，是保护商标专用权的法律。\n\n主要内容：\n1. 商标注册的申请：自然人、法人或者其他组织在生产经营活动中，对其商品或者服务需要取得商标专用权的，应当向商标局申请商标注册\n2. 商标注册的审查和核准：商标局对申请注册的商标进行审查，符合规定的予以初步审定公告\n3. 注册商标的续展、变更、转让和使用许可：注册商标有效期为十年，自核准注册之日起计算\n4. 注册商标的无效宣告：已经注册的商标，违反本法规定的，可以由商标局宣告该注册商标无效\n5. 商标使用的管理：商标注册人应当对其使用注册商标的商品质量负责\n6. 注册商标专用权的保护：注册商标的专用权，以核准注册的商标和核定使用的商品为限\n\n商标侵权行为：\n- 未经商标注册人的许可，在同一种商品上使用与其注册商标相同的商标\n- 未经商标注册人的许可，在同一种商品上使用与其注册商标近似的商标，或者在类似商品上使用与其注册商标相同或者近似的商标，容易导致混淆\n- 销售侵犯注册商标专用权的商品\n- 伪造、擅自制造他人注册商标标识或者销售伪造、擅自制造的注册商标标识\n- 未经商标注册人同意，更换其注册商标并将该更换商标的商品又投入市场\n- 故意为侵犯他人商标专用权行为提供便利条件，帮助他人实施侵犯商标专用权行为'
            },
            {
                'title': '中华人民共和国著作权法',
                'category': '知识产权法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1990年9月7日\n【施行日期】1991年6月1日\n【最新修正】2020年11月11日\n\n著作权法共分六章六十七条，是保护文学、艺术和科学作品作者的著作权的法律。\n\n著作权的客体：\n- 文字作品\n- 口述作品\n- 音乐、戏剧、曲艺、舞蹈、杂技艺术作品\n- 美术、建筑作品\n- 摄影作品\n- 视听作品\n- 工程设计图、产品设计图、地图、示意图等图形作品和模型作品\n- 计算机软件\n- 符合作品特征的其他智力成果\n\n著作权的内容：\n1. 人身权：发表权、署名权、修改权、保护作品完整权\n2. 财产权：复制权、发行权、出租权、展览权、表演权、放映权、广播权、信息网络传播权、摄制权、改编权、翻译权、汇编权等\n\n著作权的保护期限：\n- 作者的署名权、修改权、保护作品完整权的保护期不受限制\n- 自然人的作品，其发表权、财产权的保护期为作者终生及其死亡后五十年\n- 法人或者非法人组织的作品、著作权由法人或者非法人组织享有的职务作品，其发表权、财产权的保护期为五十年\n\n合理使用：在下列情况下使用作品，可以不经著作权人许可，不向其支付报酬，但应当指明作者姓名或者名称、作品名称，并且不得影响该作品的正常使用，也不得不合理地损害著作权人的合法权益：\n- 为个人学习、研究或者欣赏，使用他人已经发表的作品\n- 为介绍、评论某一作品或者说明某一问题，在作品中适当引用他人已经发表的作品\n- 为报道新闻，在报纸、期刊、广播电台、电视台等媒体中不可避免地再现或者引用已经发表的作品'
            },
            {
                'title': '中华人民共和国专利法',
                'category': '知识产权法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1984年3月12日\n【施行日期】1985年4月1日\n【最新修正】2020年10月17日\n\n专利法共分八章七十六条，是保护发明创造专利权的法律。\n\n专利的种类：\n1. 发明专利：对产品、方法或者其改进所提出的新的技术方案\n2. 实用新型专利：对产品的形状、构造或者其结合所提出的适于实用的新的技术方案\n3. 外观设计专利：对产品的整体或者局部的形状、图案或者其结合以及色彩与形状、图案的结合所作出的富有美感并适于工业应用的新设计\n\n授予专利的条件：\n- 新颖性：在申请日以前没有同样的发明或者实用新型在国内外出版物上公开发表过、在国内公开使用过或者以其他方式为公众所知\n- 创造性：同申请日以前已有的技术相比，该发明有突出的实质性特点和显著的进步，该实用新型有实质性特点和进步\n- 实用性：该发明或者实用新型能够制造或者使用，并且能够产生积极效果\n\n专利权的期限：\n- 发明专利的期限为二十年\n- 实用新型专利权的期限为十年\n- 外观设计专利权的期限为十五年\n均自申请日起计算\n\n专利侵权：未经专利权人许可，实施其专利，即侵犯其专利权，引起纠纷的，由当事人协商解决；不愿协商或者协商不成的，专利权人或者利害关系人可以向人民法院起诉，也可以请求管理专利工作的部门处理'
            },
            {
                'title': '中华人民共和国行政处罚法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1996年3月17日\n【施行日期】1996年10月1日\n【最新修正】2021年1月22日\n\n行政处罚法共分八章八十六条，是规范行政处罚的设定和实施的法律。\n\n行政处罚的种类：\n1. 警告、通报批评\n2. 罚款、没收违法所得、没收非法财物\n3. 暂扣许可证件、降低资质等级、吊销许可证件\n4. 限制开展生产经营活动、责令停产停业、责令关闭、限制从业\n5. 行政拘留\n6. 法律、行政法规规定的其他行政处罚\n\n行政处罚的设定：\n- 法律可以设定各种行政处罚\n- 限制人身自由的行政处罚，只能由法律设定\n- 行政法规可以设定除限制人身自由以外的行政处罚\n- 地方性法规可以设定除限制人身自由、吊销营业执照以外的行政处罚\n- 国务院部门规章可以在法律、行政法规规定的给予行政处罚的行为、种类和幅度的范围内作出具体规定\n\n行政处罚的程序：\n1. 简易程序：违法事实确凿并有法定依据，对公民处以二百元以下、对法人或者其他组织处以三千元以下罚款或者警告的行政处罚的，可以当场作出行政处罚决定\n2. 一般程序：行政机关发现公民、法人或者其他组织有依法应当给予行政处罚的行为的，必须全面、客观、公正地调查，收集有关证据；必要时，依照法律、法规的规定，可以进行检查\n3. 听证程序：行政机关作出责令停产停业、吊销许可证或者执照、较大数额罚款等行政处罚决定之前，应当告知当事人有要求举行听证的权利；当事人要求听证的，行政机关应当组织听证'
            },
            {
                'title': '中华人民共和国行政复议法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1999年4月29日\n【施行日期】1999年10月1日\n【最新修正】2023年9月1日\n\n行政复议法共分七章七十八条，是保护公民、法人和其他组织的合法权益，保障和监督行政机关依法行使职权的法律。\n\n行政复议范围：\n- 对行政机关作出的警告、罚款、没收违法所得、没收非法财物、责令停产停业、暂扣或者吊销许可证、暂扣或者吊销执照、行政拘留等行政处罚决定不服的\n- 对行政机关作出的限制人身自由或者查封、扣押、冻结财产等行政强制措施决定不服的\n- 对行政机关作出的有关许可证、执照、资质证、资格证等证书变更、中止、撤销的决定不服的\n- 对行政机关作出的关于确认土地、矿藏、水流、森林、山岭、草原、荒地、滩涂、海域等自然资源的所有权或者使用权的决定不服的\n- 认为行政机关侵犯合法的经营自主权的\n- 认为行政机关变更或者废止农业承包合同，侵犯其合法权益的\n- 认为行政机关违法集资、征收财物、摊派费用或者违法要求履行其他义务的\n- 认为符合法定条件，申请行政机关颁发许可证、执照、资质证、资格证等证书，或者申请行政机关审批、登记有关事项，行政机关没有依法办理的\n- 申请行政机关履行保护人身权利、财产权利、受教育权利的法定职责，行政机关没有依法履行的\n- 申请行政机关依法发放抚恤金、社会保险金或者最低生活保障费，行政机关没有依法发放的\n- 认为行政机关的其他具体行政行为侵犯其合法权益的\n\n行政复议程序：\n1. 申请：公民、法人或者其他组织认为具体行政行为侵犯其合法权益的，可以自知道该具体行政行为之日起六十日内提出行政复议申请\n2. 受理：行政复议机关收到行政复议申请后，应当在五日内进行审查\n3. 审理：行政复议原则上采取书面审查的办法，但是申请人提出要求或者行政复议机关负责法制工作的机构认为有必要时，可以向有关组织和人员调查情况，听取申请人、被申请人和第三人的意见\n4. 决定：行政复议机关应当自受理申请之日起六十日内作出行政复议决定'
            },
            {
                'title': '中华人民共和国行政诉讼法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会\n【发布日期】1989年4月4日\n【施行日期】1990年10月1日\n【最新修正】2017年6月27日\n\n行政诉讼法共分十二章一百零三条，是保护公民、法人和其他组织的合法权益，监督行政机关依法行使职权的法律。\n\n行政诉讼受案范围：\n- 对行政拘留、暂扣或者吊销许可证和执照、责令停产停业、没收违法所得、没收非法财物、罚款、警告等行政处罚不服的\n- 对限制人身自由或者对财产的查封、扣押、冻结等行政强制措施和行政强制执行不服的\n- 申请行政许可，行政机关拒绝或者在法定期限内不予答复，或者对行政机关作出的有关行政许可的其他决定不服的\n- 对行政机关作出的关于确认土地、矿藏、水流、森林、山岭、草原、荒地、滩涂、海域等自然资源的所有权或者使用权的决定不服的\n- 对征收、征用决定及其补偿决定不服的\n- 申请行政机关履行保护人身权、财产权等合法权益的法定职责，行政机关拒绝履行或者不予答复的\n- 认为行政机关侵犯其经营自主权或者农村土地承包经营权、农村土地经营权的\n- 认为行政机关滥用行政权力排除或者限制竞争的\n- 认为行政机关违法集资、摊派费用或者违法要求履行其他义务的\n- 认为行政机关没有依法支付抚恤金、最低生活保障待遇或者社会保险待遇的\n- 认为行政机关不依法履行、未按照约定履行或者违法变更、解除政府特许经营协议、土地房屋征收补偿协议等协议的\n- 认为行政机关侵犯其他人身权、财产权等合法权益的\n\n行政诉讼管辖：\n- 基层人民法院管辖第一审行政案件\n- 中级人民法院管辖下列第一审行政案件：\n  - 对国务院部门或者县级以上地方人民政府所作的行政行为提起诉讼的案件\n  - 海关处理的案件\n  - 本辖区内重大、复杂的案件\n  - 其他法律规定由中级人民法院管辖的案件'
            },
            {
                'title': '中华人民共和国个人信息保护法',
                'category': '消费者权益保护',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2021年8月20日\n【施行日期】2021年11月1日\n\n个人信息保护法共分八章七十四条，是保护个人信息权益、规范个人信息处理活动的法律。\n\n个人信息的定义：以电子或者其他方式记录的与已识别或者可识别的自然人有关的各种信息，不包括匿名化处理后的信息\n\n个人信息处理的基本原则：\n1. 合法、正当、必要原则：处理个人信息应当遵循合法、正当、必要和诚信原则，不得通过误导、欺诈、胁迫等方式处理个人信息\n2. 最小必要原则：处理个人信息应当具有明确、合理的目的，并应当与处理目的直接相关，采取对个人权益影响最小的方式\n3. 公开透明原则：处理个人信息应当公开个人信息处理规则，明示处理的目的、方式和范围\n4. 信息质量原则：处理个人信息应当保证个人信息的质量，避免因个人信息不准确、不完整对个人权益造成不利影响\n5. 责任原则：个人信息处理者应当对其个人信息处理活动负责，并采取必要措施保障所处理的个人信息的安全\n\n个人信息主体的权利：\n- 知情同意权：个人有权知道个人信息被如何处理，并有权拒绝同意\n- 查阅复制权：个人有权查阅、复制其个人信息\n- 更正补充权：个人发现其个人信息不准确或者不完整的，有权请求个人信息处理者更正、补充\n- 删除权：个人有权请求个人信息处理者删除其个人信息\n- 撤回同意权：个人有权撤回其对个人信息处理的同意\n- 信息携带权：个人有权请求个人信息处理者将其个人信息转移至其指定的个人信息处理者'
            },
            {
                'title': '中华人民共和国数据安全法',
                'category': '消费者权益保护',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2021年6月10日\n【施行日期】2021年9月1日\n\n数据安全法共分七章五十五条，是规范数据处理活动、保障数据安全的法律。\n\n数据安全工作的基本原则：\n1. 坚持总体国家安全观\n2. 建立健全数据安全治理体系\n3. 提高数据安全保障能力\n4. 维护数据安全，应当坚持预防为主、防治结合，强化监测预警和应急处置\n\n数据分类分级制度：\n- 国家建立数据分类分级保护制度，根据数据在经济社会发展中的重要程度，以及一旦遭到篡改、破坏、泄露或者非法获取、非法利用，对国家安全、公共利益或者个人、组织合法权益造成的危害程度，对数据实行分类分级保护\n- 国家数据安全工作协调机制统筹协调有关部门制定重要数据目录，加强对重要数据的保护\n- 关系国家安全、国民经济命脉、重要民生、重大公共利益等数据属于国家核心数据，实行更加严格的管理制度\n\n数据安全义务：\n- 数据处理者应当按照规定建立健全全流程数据安全管理制度，组织开展数据安全教育培训，采取相应的技术措施和其他必要措施，保障数据安全\n- 重要数据的处理者应当明确数据安全负责人和管理机构，落实数据安全保护责任\n- 数据处理者应当对其数据处理活动定期开展风险评估，并向有关主管部门报送风险评估报告'
            },
            {
                'title': '中华人民共和国未成年人保护法',
                'category': '婚姻法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1991年9月4日\n【施行日期】1992年1月1日\n【最新修订】2020年10月17日\n【施行日期】2021年6月1日\n\n未成年人保护法共分九章一百三十二条，是保护未成年人身心健康、保障未成年人合法权益的法律。\n\n四大保护体系：\n1. 家庭保护：父母或者其他监护人应当依法履行对未成年人的监护职责和抚养义务\n2. 学校保护：学校应当全面贯彻国家教育方针，坚持立德树人，实施素质教育，提高教育质量\n3. 社会保护：全社会应当树立关心、爱护未成年人的良好风尚\n4. 网络保护：国家、社会、学校和家庭应当加强未成年人网络素养宣传教育，培养和提高未成年人的网络素养\n5. 政府保护：县级以上人民政府应当建立未成年人保护工作协调机制\n6. 司法保护：公安机关、人民检察院、人民法院以及司法行政部门，应当依法履行职责，在司法活动中保护未成年人的合法权益\n\n未成年人的权利：\n- 生存权：未成年人享有生命权、健康权等权利\n- 发展权：未成年人享有受教育权，国家、社会、学校和家庭应当尊重和保障未成年人的受教育权\n- 受保护权：未成年人依法平等地享有各项权利，不因本人及其父母或者其他监护人的民族、种族、性别、户籍、职业、宗教信仰、教育程度、家庭状况、身心健康状况等受到歧视\n- 参与权：未成年人有权参与与其年龄、智力相适应的民事活动\n\n禁止行为：\n- 禁止虐待、遗弃未成年人\n- 禁止溺婴和其他残害婴儿的行为\n- 禁止拐卖、绑架未成年人\n- 禁止胁迫、诱骗、利用未成年人乞讨\n- 禁止组织未成年人进行有害其身心健康的表演等活动'
            },
            {
                'title': '中华人民共和国老年人权益保障法',
                'category': '婚姻法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1996年8月29日\n【施行日期】1996年10月1日\n【最新修正】2018年12月29日\n\n老年人权益保障法共分九章八十五条，是保障老年人合法权益、发展老龄事业的法律。\n\n老年人的定义：本法所称老年人是指六十周岁以上的公民\n\n老年人的权利：\n1. 获得物质帮助的权利：国家通过基本养老保险制度，保障老年人的基本生活；通过基本医疗保险制度，保障老年人的基本医疗需要\n2. 享受社会服务和社会优待的权利：地方各级人民政府和有关部门应当采取措施，发展城乡社区养老服务，为居家老年人提供生活照料、紧急救援、医疗护理、精神慰藉、心理咨询等多种形式的服务\n3. 参与社会发展和共享发展成果的权利：国家和社会应当重视、珍惜老年人的知识、技能、经验和优良品德，发挥老年人的专长和作用，保障老年人参与经济、政治、文化和社会生活\n\n家庭赡养与扶养：\n- 赡养人应当履行对老年人经济上供养、生活上照料和精神上慰藉的义务，照顾老年人的特殊需要\n- 赡养人应当使患病的老年人及时得到治疗和护理；对经济困难的老年人，应当提供医疗费用\n- 赡养人应当妥善安排老年人的住房，不得强迫老年人居住或者迁居条件低劣的房屋\n- 赡养人有义务耕种或者委托他人耕种老年人承包的田地，照管或者委托他人照管老年人的林木和牲畜等，收益归老年人所有\n\n社会服务：\n- 地方各级人民政府和有关部门应当采取措施，发展城乡社区养老服务，为居家老年人提供生活照料、紧急救援、医疗护理、精神慰藉、心理咨询等多种形式的服务\n- 国家鼓励兴办养老机构，支持养老机构的发展\n- 养老机构应当与接受服务的老年人或者其代理人签订服务协议，明确双方的权利、义务'
            },
            {
                'title': '中华人民共和国义务教育法',
                'category': '婚姻法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1986年4月12日\n【施行日期】1986年7月1日\n【最新修订】2018年12月29日\n\n义务教育法共分八章六十三条，是保障适龄儿童、少年接受义务教育的法律。\n\n义务教育的性质：\n- 国家实行九年义务教育制度\n- 义务教育是国家统一实施的所有适龄儿童、少年必须接受的教育，是国家必须予以保障的公益性事业\n- 实施义务教育，不收学费、杂费\n\n义务教育的基本特征：\n1. 强制性：适龄儿童、少年的父母或者其他法定监护人应当依法保证其按时入学接受并完成义务教育\n2. 免费性：国家建立义务教育经费保障机制，保证义务教育制度实施\n3. 普及性：凡具有中华人民共和国国籍的适龄儿童、少年，不分性别、民族、种族、家庭财产状况、宗教信仰等，依法享有平等接受义务教育的权利\n\n学校的职责：\n- 学校应当按照规定标准完成教育教学任务，保证教育教学质量\n- 学校应当把德育放在首位，寓德育于教育教学之中\n- 学校应当保证学生的课外活动时间，组织开展文化娱乐等课外活动\n- 学校不得违反国家规定收取费用，不得以向学生推销或者变相推销商品、服务等方式谋取利益\n\n教师的权利与义务：\n- 教师享有法律规定的权利，履行法律规定的义务，应当为人师表，忠诚于人民的教育事业\n- 教师应当取得国家规定的教师资格\n- 各级人民政府保障教师工资福利和社会保险待遇，改善教师工作和生活条件'
            },
            {
                'title': '中华人民共和国治安管理处罚法',
                'category': '刑法',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2005年8月28日\n【施行日期】2006年3月1日\n【最新修正】2012年10月26日\n\n治安管理处罚法共分六章一百一十九条，是维护社会治安秩序、保障公共安全的法律。\n\n治安管理处罚的种类：\n1. 警告\n2. 罚款\n3. 行政拘留\n4. 吊销公安机关发放的许可证\n对违反治安管理的外国人，可以附加适用限期出境或者驱逐出境\n\n常见治安违法行为：\n1. 扰乱公共秩序：扰乱机关、团体、企业、事业单位秩序，致使工作、生产、营业、医疗、教学、科研不能正常进行，尚未造成严重损失的\n2. 妨害公共安全：违反国家规定，制造、买卖、储存、运输、邮寄、携带、使用、提供、处置爆炸性、毒害性、放射性、腐蚀性物质或者传染病病原体等危险物质的\n3. 侵犯人身权利、财产权利：殴打他人的，或者故意伤害他人身体的\n4. 妨害社会管理：阻碍国家机关工作人员依法执行职务的\n\n处罚程序：\n1. 调查：公安机关对报案、控告、举报或者违反治安管理行为人主动投案，以及其他行政主管部门、司法机关移送的违反治安管理案件，应当及时受理，并进行登记\n2. 决定：治安管理处罚由县级以上人民政府公安机关决定；其中警告、五百元以下的罚款可以由公安派出所决定\n3. 执行：对被决定给予行政拘留处罚的人，由作出决定的公安机关送达拘留所执行\n\n处罚时效：违反治安管理行为在六个月内没有被公安机关发现的，不再处罚'
            },
            {
                'title': '中华人民共和国民法典物权编',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会\n【发布日期】2020年5月28日\n【施行日期】2021年1月1日\n\n物权编共分五编二十章二百五十八条，是规范物的归属和利用的法律制度。\n\n物权的基本原则：\n1. 物权法定原则：物权的种类和内容，由法律规定\n2. 一物一权原则：一个物上只能设立一个所有权\n3. 公示公信原则：不动产物权的设立、变更、转让和消灭，应当依照法律规定登记；动产物权的设立和转让，应当依照法律规定交付\n\n物权的种类：\n1. 所有权：所有权人对自己的不动产或者动产，依法享有占有、使用、收益和处分的权利\n2. 用益物权：用益物权人对他人所有的不动产或者动产，依法享有占有、使用和收益的权利。包括土地承包经营权、建设用地使用权、宅基地使用权、居住权、地役权\n3. 担保物权：担保物权人在债务人不履行到期债务或者发生当事人约定的实现担保物权的情形，依法享有就担保财产优先受偿的权利。包括抵押权、质权、留置权\n\n物权的保护：\n- 物权受到侵害的，权利人可以通过和解、调解、仲裁、诉讼等途径解决\n- 因物权的归属、内容发生争议的，利害关系人可以请求确认权利\n- 无权占有不动产或者动产的，权利人可以请求返还原物\n- 妨害物权或者可能妨害物权的，权利人可以请求排除妨害或者消除危险\n- 造成不动产或者动产毁损的，权利人可以依法请求修理、重作、更换或者恢复原状'
            },
            {
                'title': '中华人民共和国产品质量法',
                'category': '消费者权益保护',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1993年2月22日\n【施行日期】1993年9月1日\n【最新修正】2018年12月29日\n\n产品质量法共分七章七十四条，是加强对产品质量的监督管理、提高产品质量水平的法律。\n\n产品质量责任：\n- 生产者应当对其生产的产品质量负责\n- 销售者应当建立并执行进货检查验收制度，验明产品合格证明和其他标识\n- 生产者、销售者依照本法规定承担产品质量责任\n\n产品质量要求：\n1. 不存在危及人身、财产安全的不合理的危险，有保障人体健康和人身、财产安全的国家标准、行业标准的，应当符合该标准\n2. 具备产品应当具备的使用性能，但是，对产品存在使用性能的瑕疵作出说明的除外\n3. 符合在产品或者其包装上注明采用的产品标准，符合以产品说明、实物样品等方式表明的质量状况\n\n产品标识要求：\n- 有产品质量检验合格证明\n- 有中文标明的产品名称、生产厂厂名和厂址\n- 根据产品的特点和使用要求，需要标明产品规格、等级、所含主要成份的名称和含量的，用中文相应予以标明\n- 限期使用的产品，应当在显著位置清晰地标明生产日期和安全使用期或者失效日期\n- 使用不当，容易造成产品本身损坏或者可能危及人身、财产安全的产品，应当有警示标志或者中文警示说明\n\n损害赔偿：\n- 因产品存在缺陷造成人身、缺陷产品以外的其他财产损害的，生产者应当承担赔偿责任\n- 由于销售者的过错使产品存在缺陷，造成人身、他人财产损害的，销售者应当承担赔偿责任\n- 因产品存在缺陷造成受害人人身伤害的，侵害人应当赔偿医疗费、治疗期间的护理费、因误工减少的收入等费用'
            },
            {
                'title': '中华人民共和国公司法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1993年12月29日\n【施行日期】1994年7月1日\n【最新修订】2023年12月29日\n【施行日期】2024年7月1日\n\n公司法共分十五章二百六十六条，是规范公司的组织和行为的法律。\n\n公司的类型：\n1. 有限责任公司：股东以其认缴的出资额为限对公司承担责任，公司以其全部财产对公司的债务承担责任\n2. 股份有限公司：股东以其认购的股份为限对公司承担责任，公司以其全部财产对公司的债务承担责任\n\n公司设立条件：\n有限责任公司：\n- 股东符合法定人数（五十个以下股东出资设立）\n- 有符合公司章程规定的全体股东认缴的出资额\n- 股东共同制定公司章程\n- 有公司名称，建立符合有限责任公司要求的组织机构\n- 有公司住所\n\n股份有限公司：\n- 发起人符合法定人数（二人以上二百人以下为发起人）\n- 有符合公司章程规定的全体发起人认购的股本总额或者募集的实收股本总额\n- 股份发行、筹办事项符合法律规定\n- 发起人制订公司章程，采用募集方式设立的经创立大会通过\n- 有公司名称，建立符合股份有限公司要求的组织机构\n- 有公司住所\n\n公司组织机构：\n1. 股东会/股东大会：公司的权力机构，由全体股东组成\n2. 董事会/执行董事：公司的执行机构，对股东会负责\n3. 监事会/监事：公司的监督机构，对董事、高级管理人员执行公司职务的行为进行监督\n4. 经理：由董事会决定聘任或者解聘，负责公司的日常经营管理工作'
            },
            {
                'title': '中华人民共和国合伙企业法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1997年2月23日\n【施行日期】1997年8月1日\n【最新修订】2006年8月27日\n【施行日期】2007年6月1日\n\n合伙企业法共分六章一百零九条，是规范合伙企业的设立、经营、解散和清算的法律。\n\n合伙企业的类型：\n1. 普通合伙企业：由普通合伙人组成，合伙人对合伙企业债务承担无限连带责任\n2. 有限合伙企业：由普通合伙人和有限合伙人组成，普通合伙人对合伙企业债务承担无限连带责任，有限合伙人以其认缴的出资额为限对合伙企业债务承担责任\n\n普通合伙企业设立条件：\n- 有二个以上合伙人，合伙人为自然人的，应当具有完全民事行为能力\n- 有书面合伙协议\n- 有合伙人认缴或者实际缴付的出资\n- 有合伙企业的名称和生产经营场所\n- 法律、行政法规规定的其他条件\n\n合伙人的权利：\n- 合伙人对执行合伙事务享有同等的权利\n- 按照合伙协议的约定或者经全体合伙人决定，可以委托一个或者数个合伙人对外代表合伙企业，执行合伙事务\n- 合伙人有权查阅合伙企业会计账簿等财务资料\n- 合伙人分别执行合伙事务的，执行事务合伙人可以对其他合伙人执行的事务提出异议\n\n合伙人的义务：\n- 合伙人不得自营或者同他人合作经营与本合伙企业相竞争的业务\n- 除合伙协议另有约定或者经全体合伙人一致同意外，合伙人不得同本合伙企业进行交易\n- 合伙人不得从事损害本合伙企业利益的活动\n\n入伙与退伙：\n- 新合伙人入伙，除合伙协议另有约定外，应当经全体合伙人一致同意，并依法订立书面入伙协议\n- 入伙的新合伙人与原合伙人享有同等权利，承担同等责任\n- 合伙人有下列情形之一的，可以退伙：合伙协议约定的退伙事由出现；经全体合伙人一致同意；发生合伙人难以继续参加合伙的事由；其他合伙人严重违反合伙协议约定的义务'
            },
            {
                'title': '中华人民共和国个人独资企业法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1999年8月30日\n【施行日期】2000年1月1日\n\n个人独资企业法共分六章四十八条，是规范个人独资企业的行为、保护个人独资企业投资人和债权人的合法权益的法律。\n\n个人独资企业的定义：\n本法所称个人独资企业，是指依照本法在中国境内设立，由一个自然人投资，财产为投资人个人所有，投资人以其个人财产对企业债务承担无限责任的经营实体。\n\n设立条件：\n- 投资人为一个自然人\n- 有合法的企业名称\n- 有投资人申报的出资\n- 有固定的生产经营场所和必要的生产经营条件\n- 有必要的从业人员\n\n投资人的权利：\n- 个人独资企业投资人对本企业的财产依法享有所有权，其有关权利可以依法进行转让或继承\n- 投资人可以自行管理企业事务，也可以委托或者聘用其他具有民事行为能力的人负责企业的事务管理\n- 投资人委托或者聘用他人管理个人独资企业事务，应当与受托人或者被聘用的人签订书面合同，明确委托的具体内容和授予的权利范围\n\n个人独资企业的解散：\n个人独资企业有下列情形之一时，应当解散：\n- 投资人决定解散\n- 投资人死亡或者被宣告死亡，无继承人或者继承人决定放弃继承\n- 被依法吊销营业执照\n- 法律、行政法规规定的其他情形\n\n清算：\n- 个人独资企业解散，由投资人自行清算或者由债权人申请人民法院指定清算人进行清算\n- 个人独资企业解散后，原投资人对个人独资企业存续期间的债务仍应承担偿还责任，但债权人在五年内未向债务人提出偿债请求的，该责任消灭\n- 个人独资企业财产不足以清偿债务的，投资人应当以其个人的其他财产予以清偿'
            },
            {
                'title': '中华人民共和国企业破产法',
                'category': '民法典',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】2006年8月27日\n【施行日期】2007年6月1日\n\n企业破产法共分十二章一百三十六条，是规范企业破产程序、公平清理债权债务的法律。\n\n破产申请条件：\n企业法人不能清偿到期债务，并且资产不足以清偿全部债务或者明显缺乏清偿能力的，依照本法规定清理债务。\n企业法人有前款规定情形，或者有明显丧失清偿能力可能的，可以依照本法规定进行重整。\n\n破产程序：\n1. 申请：债务人有本法第二条规定的情形，可以向人民法院提出重整、和解或者破产清算申请；债务人不能清偿到期债务，债权人可以向人民法院提出对债务人进行重整或者破产清算的申请\n2. 受理：人民法院裁定受理破产申请的，应当同时指定管理人\n3. 债权申报：人民法院受理破产申请后，应当确定债权人申报债权的期限。债权申报期限自人民法院发布受理破产申请公告之日起计算，最短不得少于三十日，最长不得超过三个月\n4. 债权人会议：依法申报债权的债权人为债权人会议的成员，有权参加债权人会议，享有表决权\n5. 重整：债务人或者债权人可以依照本法规定，直接向人民法院申请对债务人进行重整\n6. 和解：债务人可以依照本法规定，直接向人民法院申请和解；也可以在人民法院受理破产申请后、宣告债务人破产前，向人民法院申请和解\n7. 破产清算：企业法人有本法第二条第一款规定的情形，经人民法院裁定宣告破产后，进入破产清算程序\n\n破产财产分配顺序：\n破产财产在优先清偿破产费用和共益债务后，依照下列顺序清偿：\n- 破产人所欠职工的工资和医疗、伤残补助、抚恤费用，所欠的应当划入职工个人账户的基本养老保险、基本医疗保险费用，以及法律、行政法规规定应当支付给职工的补偿金\n- 破产人欠缴的除前项规定以外的社会保险费用和破产人所欠税款\n- 普通破产债权\n破产财产不足以清偿同一顺序的清偿要求的，按照比例分配'
            },
            {
                'title': '中华人民共和国反不正当竞争法',
                'category': '消费者权益保护',
                'content': '【发布机关】全国人民代表大会常务委员会\n【发布日期】1993年9月2日\n【施行日期】1993年12月1日\n【最新修订】2019年4月23日\n\n反不正当竞争法共分五章三十二条，是制止不正当竞争行为、保护经营者和消费者的合法权益的法律。\n\n不正当竞争行为的种类：\n1. 混淆行为：经营者不得实施下列混淆行为，引人误认为是他人商品或者与他人存在特定联系：\n   - 擅自使用与他人有一定影响的商品名称、包装、装潢等相同或者近似的标识\n   - 擅自使用他人有一定影响的企业名称（包括简称、字号等）、社会组织名称（包括简称等）、姓名（包括笔名、艺名、译名等）\n   - 擅自使用他人有一定影响的域名主体部分、网站名称、网页等\n   - 其他足以引人误认为是他人商品或者与他人存在特定联系的混淆行为\n\n2. 商业贿赂：经营者不得采用财物或者其他手段贿赂下列单位或者个人，以谋取交易机会或者竞争优势\n\n3. 虚假宣传：经营者不得对其商品的性能、功能、质量、销售状况、用户评价、曾获荣誉等作虚假或者引人误解的商业宣传，欺骗、误导消费者\n\n4. 侵犯商业秘密：经营者不得实施下列侵犯商业秘密的行为：\n   - 以盗窃、贿赂、欺诈、胁迫、电子侵入或者其他不正当手段获取权利人的商业秘密\n   - 披露、使用或者允许他人使用以前项手段获取的权利人的商业秘密\n   - 违反保密义务或者违反权利人有关保守商业秘密的要求，披露、使用或者允许他人使用其所掌握的商业秘密\n\n5. 不正当有奖销售：经营者进行有奖销售不得存在下列情形：\n   - 所设奖的种类、兑奖条件、奖金金额或者奖品等有奖销售信息不明确，影响兑奖\n   - 采用谎称有奖或者故意让内定人员中奖的欺骗方式进行有奖销售\n   - 抽奖式的有奖销售，最高奖的金额超过五万元\n\n6. 商业诋毁：经营者不得编造、传播虚假信息或者误导性信息，损害竞争对手的商业信誉、商品声誉\n\n7. 网络不正当竞争行为：经营者利用网络从事生产经营活动，应当遵守本法的各项规定'
            }
        ]

        for knowledge_data in legal_knowledge_data:
            existing = LegalKnowledge.query.filter_by(title=knowledge_data['title']).first()
            if existing:
                existing.category = knowledge_data['category']
                existing.content = knowledge_data['content']
                print(f'  - 法律知识「{knowledge_data["title"]}」更新完成')
            else:
                knowledge = LegalKnowledge(**knowledge_data)
                db.session.add(knowledge)
                print(f'  - 法律知识「{knowledge_data["title"]}」创建完成')
        print(f'  - 法律知识库插入完成（{len(legal_knowledge_data)}条）')

        # ========== 咨询测试数据 ==========
        print('正在插入咨询测试数据...')

        if not ConsultSession.query.filter_by(id=1).first():
            # 获取user1和lawyer1的ID
            user1_obj = User.query.filter_by(username='user1').first()
            lawyer1_obj = User.query.filter_by(username='lawyer1').first()
            if user1_obj and lawyer1_obj:
                # 会话1
                session1 = ConsultSession(
                    user_id=user1_obj.id,
                    lawyer_id=lawyer1_obj.id,
                    status='ongoing',
                    last_message='好的，感谢律师的解答。',
                    last_msg_time=datetime.now()
                )
                db.session.add(session1)
                db.session.flush()

                messages1 = [
                    {'sender_type': 'user', 'sender_id': user1_obj.id, 'content': '律师你好，我想咨询一下劳动合同纠纷的问题。'},
                    {'sender_type': 'lawyer', 'sender_id': lawyer1_obj.id, 'content': '您好，请说具体一点，您遇到了什么情况？'},
                    {'sender_type': 'user', 'sender_id': user1_obj.id, 'content': '好的，感谢律师的解答。'}
                ]
                for msg_data in messages1:
                    msg = ConsultMessage(session_id=session1.id, **msg_data)
                    db.session.add(msg)

                # 会话2
                session2 = ConsultSession(
                    user_id=user1_obj.id,
                    lawyer_id=lawyer1_obj.id,
                    status='closed',
                    last_message='建议您收集好相关证据后向劳动仲裁委员会申请仲裁。',
                    last_msg_time=datetime.now()
                )
                db.session.add(session2)
                db.session.flush()

                messages2 = [
                    {'sender_type': 'user', 'sender_id': user1_obj.id, 'content': '公司拖欠工资三个月了，应该怎么办？'},
                    {'sender_type': 'lawyer', 'sender_id': lawyer1_obj.id, 'content': '可以先与公司协商解决，协商不成可以向劳动监察部门投诉或者申请劳动仲裁。'},
                    {'sender_type': 'user', 'sender_id': user1_obj.id, 'content': '需要准备什么证据吗？'}
                ]
                for msg_data in messages2:
                    msg = ConsultMessage(session_id=session2.id, **msg_data)
                    db.session.add(msg)
                print('  - 咨询测试数据插入完成（2个会话，每个3条消息）')
        else:
            print('  - 咨询测试数据已存在，跳过')

        # ========== 委托测试数据 3条 ==========
        print('正在插入委托测试数据...')

        user1_obj = User.query.filter_by(username='user1').first()
        lawyer1_obj = User.query.filter_by(username='lawyer1').first()

        if user1_obj and lawyer1_obj:
            entrust_data = [
                {'title': '劳动合同纠纷委托', 'description': '公司违法解除劳动合同，要求支付赔偿金', 'status': 'pending'},
                {'title': '货款催收委托', 'description': '客户拖欠货款20万元，多次催收无果', 'status': 'processing'},
                {'title': '合同起草委托', 'description': '需要起草一份商业合作合同', 'status': 'completed'}
            ]

            for i, data in enumerate(entrust_data, 1):
                existing = CaseEntrust.query.filter_by(title=data['title']).first()
                if not existing:
                    entrust = CaseEntrust(
                        user_id=user1_obj.id,
                        lawyer_id=lawyer1_obj.id,
                        **data,
                        amount=50000 if data['status'] != 'completed' else 10000
                    )
                    db.session.add(entrust)
            print('  - 委托测试数据插入完成（3条）')
        else:
            print('  - 委托测试数据跳过（用户不存在）')

        # 提交所有更改
        db.session.commit()
        print('测试数据插入完成')

        # 打印各表数据条数
        print('=' * 50)
        print('数据统计：')
        print(f'  - sys_user表: {User.query.count()}条')
        print(f'  - lawyer_profile表: {LawyerProfile.query.count()}条')
        print(f'  - consult_session表: {ConsultSession.query.count()}条')
        print(f'  - consult_message表: {ConsultMessage.query.count()}条')
        print(f'  - case_entrust表: {CaseEntrust.query.count()}条')
        print(f'  - legal_case表: {LegalCase.query.count()}条')
        print(f'  - legal_knowledge表: {LegalKnowledge.query.count()}条')
        print('=' * 50)


if __name__ == '__main__':
    print('=' * 50)
    print('法律咨询平台数据库初始化脚本')
    print('=' * 50)

    # 1. 预创建数据库
    if not create_database_if_not_exists():
        print('数据库创建失败，请检查MySQL连接配置')
        sys.exit(1)

    # 2. 初始化表和插入数据
    try:
        init_database()
        print('=' * 50)
        print('数据库初始化成功！')
        print('=' * 50)
    except Exception as e:
        print(f'数据库初始化失败: {e}')
        db.session.rollback()
        sys.exit(1)
