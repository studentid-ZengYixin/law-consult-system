"""判例检索接口测试：类型列表、全文检索降级、相似推荐打分、知识库"""
import pytest


def test_case_types(client):
    resp = client.get('/api/case/types')
    payload = resp.get_json()
    assert payload['code'] == 200
    types = payload['data']
    assert isinstance(types, list) and types
    assert '劳动争议' in types
    assert types == sorted(types)  # 接口保证稳定排序，便于前端做筛选器


def test_search_falls_back_without_fulltext_index(client):
    """sqlite 没有 MATCH 能力，接口必须降级为 LIKE 而不是 500"""
    resp = client.get('/api/case/search', query_string={'keyword': '工资', 'page': 1, 'page_size': 10})
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload['code'] == 200
    assert payload['data']['total'] >= 1


def test_search_without_keyword_returns_all(client):
    resp = client.get('/api/case/search', query_string={'page': 1, 'page_size': 10})
    payload = resp.get_json()
    assert payload['code'] == 200
    assert payload['data']['total'] == 3


def test_similar_recommend_returns_scored_cases(client):
    resp = client.post('/api/case/similar', json={
        'content': '公司拖欠工资不发，员工申请仲裁要求经济补偿',
        'top_n': 3,
    })
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload['code'] == 200
    cases = payload['data']
    assert cases, '应至少返回一条相似判例，即使没有 FULLTEXT 索引'

    scores = [item['similarity_score'] for item in cases]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= score <= 100 for score in scores)
    first = cases[0]
    for field in ('keyword_score', 'semantic_score', 'element_score', 'fulltext_score'):
        assert field in first
    assert '工资' in first['title']


def test_similar_recommend_rejects_empty_content(client):
    resp = client.post('/api/case/similar', json={'content': '   '})
    payload = resp.get_json()
    assert payload['code'] == 400


def test_similar_respects_top_n(client):
    resp = client.post('/api/case/similar', json={'content': '合同纠纷', 'top_n': 1})
    assert len(resp.get_json()['data']) == 1


def test_knowledge_search_and_detail(client):
    resp = client.get('/api/case/knowledge', query_string={'keyword': '工资'})
    payload = resp.get_json()
    assert payload['code'] == 200
    assert payload['data']['total'] >= 1

    knowledge_id = payload['data']['list'][0]['id']
    detail = client.get(f'/api/case/knowledge/detail/{knowledge_id}')
    assert detail.get_json()['code'] == 200
