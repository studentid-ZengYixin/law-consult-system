"""认证与权限测试：登录校验、JWT 角色 RBAC、限流响应、未登录拦截"""
import pytest


def test_login_success_and_role_mismatch(client):
    ok = client.post('/api/auth/login', json={
        'username': 'user_test', 'password': '123456', 'role': 'user'})
    assert ok.get_json()['code'] == 200
    assert ok.get_json()['data']['access_token']

    wrong_role = client.post('/api/auth/login', json={
        'username': 'user_test', 'password': '123456', 'role': 'admin'})
    assert wrong_role.get_json()['code'] == 400

    wrong_password = client.post('/api/auth/login', json={
        'username': 'user_test', 'password': 'bad-password', 'role': 'user'})
    assert wrong_password.get_json()['code'] == 400


def test_user_cannot_access_admin_stats(client, auth_headers):
    resp = client.get('/api/stats/overview', headers=auth_headers['user'])
    assert resp.get_json()['code'] == 403


def test_lawyer_cannot_access_admin_stats(client, auth_headers):
    resp = client.get('/api/stats/overview', headers=auth_headers['lawyer'])
    assert resp.get_json()['code'] == 403


def test_admin_can_access_stats(client, auth_headers):
    resp = client.get('/api/stats/overview', headers=auth_headers['admin'])
    payload = resp.get_json()
    assert payload['code'] == 200
    assert 'total_consult_session' in payload['data']


def test_protected_endpoint_requires_token(client):
    resp = client.get('/api/auth/info')
    assert resp.status_code == 401
    assert resp.get_json()['code'] == 401


def test_login_rate_limited(app, client):
    """开启限流后，超过阈值应返回 429 且带 Retry-After"""
    from app.utils.rate_limit import reset_limiters

    app.config['RATE_LIMIT_ENABLED'] = True
    reset_limiters()

    body = {'username': 'user_test', 'password': 'bad', 'role': 'user'}
    responses = [client.post('/api/auth/login', json=body) for _ in range(12)]

    statuses = [r.status_code for r in responses]
    assert 429 in statuses, statuses
    limited = responses[-1]
    assert limited.get_json()['code'] == 429
    assert int(limited.headers['Retry-After']) >= 1
    assert limited.headers['X-RateLimit-Limit'] == '10'
