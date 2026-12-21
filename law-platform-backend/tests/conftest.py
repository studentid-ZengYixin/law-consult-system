"""
pytest 公共夹具

策略：
    - 单测跑在 sqlite 上，不依赖本地 MySQL，保证 CI 与本地一条命令可跑；
    - MySQL 特有行为（FULLTEXT / ngram）由代码里的降级分支覆盖，
      并在 tests/test_api_case.py 中断言「索引不可用时不会 500」；
    - 每个用例前重置 embedding provider、矩阵缓存与限流器，避免跨用例污染。
"""
import os
import sys

import pytest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app, db  # noqa: E402
from app.models import LegalCase, LegalKnowledge, User  # noqa: E402


def _seed(app):
    from app.models import LawyerProfile

    admin = User(username='admin_test', role='admin', phone='13800000001',
                 email='admin@test.com', is_audit=1)
    admin.set_password('123456')

    user = User(username='user_test', role='user', phone='13800000002',
                email='user@test.com', is_audit=1)
    user.set_password('123456')

    lawyer = User(username='lawyer_test', role='lawyer', phone='13800000003',
                  email='lawyer@test.com', is_audit=1)
    lawyer.set_password('123456')
    db.session.add_all([admin, user, lawyer])
    db.session.flush()

    db.session.add(LawyerProfile(
        user_id=lawyer.id, real_name='测试律师', license_number='TEST-0001',
        practice_field='劳动争议', practice_years=5, firm_name='测试律所',
    ))

    cases = [
        ('TEST-001', '工资拖欠劳动争议案', '劳动争议',
         '某公司连续拖欠员工工资五个月，员工多次催要未果，申请劳动仲裁后诉至法院，'
         '要求支付拖欠工资及经济补偿金。', '判决公司支付拖欠工资及经济补偿金。'),
        ('TEST-002', '子女抚养权纠纷案', '婚姻家庭',
         '夫妻离婚后就未成年子女抚养权发生争议，母亲主张孩子一直由其照顾，'
         '父亲主张收入更高更有利于孩子成长。', '判决子女由母亲抚养，父亲按月支付抚养费。'),
        ('TEST-003', '机动车交通事故责任纠纷案', '交通事故',
         '被告驾驶车辆追尾原告车辆，交警认定被告负全部责任，原告主张车辆维修费、'
         '误工费及交通费损失。', '判决保险公司在交强险限额内赔付，不足部分由被告承担。'),
    ]
    for number, title, case_type, facts, judgment in cases:
        db.session.add(LegalCase(
            case_number=number, title=title, case_type=case_type, court='测试法院',
            facts=facts, judgment=judgment, legal_basis='《民法典》相关条款',
        ))

    knowledge = [
        ('工资支付与加班工资', '劳动争议', '用人单位应当按照劳动合同约定支付工资，拖欠工资的，劳动者可以解除合同并要求经济补偿。'),
        ('夫妻财产与子女抚养', '婚姻家庭', '离婚时子女抚养权应按照最有利于未成年子女的原则确定，两周岁以下一般随母亲生活。'),
        ('交通事故赔偿项目', '交通事故', '交通事故赔偿包括医疗费、误工费、护理费、残疾赔偿金等项目，先由交强险赔付。'),
    ]
    for title, category, content in knowledge:
        db.session.add(LegalKnowledge(title=title, category=category, content=content))

    db.session.commit()


@pytest.fixture()
def app(tmp_path):
    database = tmp_path / 'test.db'
    application = create_app('development', {
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{database.as_posix()}',
        'SQLALCHEMY_ECHO': False,
        'RATE_LIMIT_ENABLED': False,
        'JWT_SECRET_KEY': 'test-secret-key-for-pytest-at-least-32-bytes',
        'EMBEDDING_PROVIDER': 'local',
        'EMBEDDING_DIM': 128,
        'RAG_SIMILARITY_THRESHOLD': 0,
    })

    from app.services.embedding_service import reset_provider
    from app.utils.rate_limit import reset_limiters
    reset_provider()
    reset_limiters()

    with application.app_context():
        db.create_all()
        _seed(application)
        yield application
        db.session.remove()
        db.drop_all()

    reset_provider()
    reset_limiters()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def tokens(client):
    def _login(username, role):
        resp = client.post('/api/auth/login', json={
            'username': username, 'password': '123456', 'role': role,
        })
        payload = resp.get_json()
        assert payload['code'] == 200, payload
        return payload['data']['access_token']

    return {
        'admin': _login('admin_test', 'admin'),
        'user': _login('user_test', 'user'),
        'lawyer': _login('lawyer_test', 'lawyer'),
    }


@pytest.fixture()
def auth_headers(tokens):
    return {name: {'Authorization': f'Bearer {token}'} for name, token in tokens.items()}
