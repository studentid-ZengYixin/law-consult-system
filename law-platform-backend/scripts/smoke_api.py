"""
接口冒烟测试（连真实 MySQL，不发 LLM 请求、不写业务数据）

用途：
    pytest 跑在 sqlite 上，覆盖的是业务逻辑与降级分支；FULLTEXT 这类
    MySQL 方言能力无法在 sqlite 上验证，所以在部署前用本脚本对真实库做一次
    只读冒烟，确认检索链路没有被改坏。

用法：
    python scripts/smoke_api.py
"""
import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

from app import create_app  # noqa: E402


def check(client, name, method, path, expect_code=200, **kwargs):
    if method == 'GET':
        resp = client.get(path, **kwargs)
    else:
        resp = client.post(path, **kwargs)
    payload = resp.get_json() or {}
    ok = payload.get('code') == expect_code
    print(f"[{'PASS' if ok else 'FAIL'}] {name:28s} HTTP {resp.status_code} code={payload.get('code')} {path}")
    if not ok:
        print('        响应:', json.dumps(payload, ensure_ascii=False)[:300])
    return ok, payload


def main():
    app = create_app('development')
    client = app.test_client()
    results = []

    ok, payload = check(client, '案件类型列表', 'GET', '/api/case/types')
    results.append(ok)
    if ok:
        print('        类型:', payload['data'])

    ok, payload = check(client, '判例全文检索', 'GET', '/api/case/search',
                        query_string={'keyword': '工资', 'page': 1, 'page_size': 5})
    results.append(ok)
    if ok:
        data = payload['data']
        print(f"        total={data['total']} 返回 {len(data['list'])} 条，"
              f"首条 ft_score={data['list'][0]['ft_score'] if data['list'] else 'N/A'}")

    ok, payload = check(client, '判例筛选（类型）', 'GET', '/api/case/search',
                        query_string={'case_type': '劳动争议', 'page': 1, 'page_size': 5})
    results.append(ok)

    ok, payload = check(client, '相似判例推荐', 'POST', '/api/case/similar',
                        json={'content': '公司拖欠工资五个月，员工申请仲裁后起诉要求支付工资及经济补偿', 'top_n': 3})
    results.append(ok)
    if ok:
        for item in payload['data']:
            print(f"        {item['similarity_score']:>6.2f}  "
                  f"(kw={item['keyword_score']:.2f} sem={item['semantic_score']:.2f} "
                  f"elem={item['element_score']:.2f} ft={item['fulltext_score']:.2f})  {item['title']}")

    ok, payload = check(client, '知识库检索', 'GET', '/api/case/knowledge',
                        query_string={'keyword': '工资', 'page': 1, 'page_size': 5})
    results.append(ok)
    if ok and payload['data']['list']:
        kid = payload['data']['list'][0]['id']
        ok2, _ = check(client, '知识详情', 'GET', f'/api/case/knowledge/detail/{kid}')
        results.append(ok2)

    ok, _ = check(client, '未登录拦截', 'GET', '/api/auth/info', expect_code=401)
    results.append(ok)

    passed = sum(1 for r in results if r)
    print(f"\n冒烟结果：{passed}/{len(results)} 通过")
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
