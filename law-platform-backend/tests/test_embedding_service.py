"""向量化服务单测：本地 provider 的确定性、缓存读写、召回与阈值"""
import math

import pytest

from app.services import embedding_service as es


def test_local_provider_is_deterministic():
    provider = es.LocalHashingProvider(dim=64)
    first = provider.embed_one('公司拖欠工资')
    second = provider.embed_one('公司拖欠工资')
    assert first == second
    assert len(first) == 64


def test_local_vectors_are_l2_normalized():
    provider = es.LocalHashingProvider(dim=64)
    vector = provider.embed_one('交通事故追尾责任认定')
    norm = math.sqrt(sum(v * v for v in vector))
    assert norm == pytest.approx(1.0, abs=1e-6)


def test_similar_text_has_higher_cosine_than_unrelated():
    provider = es.LocalHashingProvider(dim=128)
    base = provider.embed_one('公司拖欠工资不发，员工要求经济补偿')
    near = provider.embed_one('公司拖欠工资，员工要求支付经济补偿')
    far = provider.embed_one('交通事故追尾，保险公司赔付维修费')
    assert sum(a * b for a, b in zip(base, near)) > sum(a * b for a, b in zip(base, far))


def test_pack_unpack_roundtrip():
    vector = [0.1, -0.25, 0.0, 0.3333]
    blob = es.pack_vector(vector)
    assert len(blob) == 4 * 4  # float32
    restored = es.unpack_vector(blob)
    assert restored == pytest.approx(vector, abs=1e-6)


def test_text_hash_ignores_case_and_punctuation():
    assert es.text_hash('公司，拖欠工资！') == es.text_hash('公司拖欠工资')


def test_default_provider_is_local(app):
    with app.app_context():
        assert es.get_provider().model_key.startswith('local')


def test_embed_documents_and_semantic_query(app):
    from app.models import LegalCase
    from app.services.embedding_service import (
        embed_documents, semantic_query, matrix_size, reset_provider,
    )

    reset_provider()
    with app.app_context():
        cases = LegalCase.query.all()
        items = [(case.id, f'{case.title}\n{case.facts}') for case in cases]
        stats = embed_documents('case', items, batch_size=2)
        assert stats['embedded'] == len(items)
        assert matrix_size('case') == len(items)

        # 二次执行应命中断点续跑，全部跳过
        again = embed_documents('case', items)
        assert again['embedded'] == 0
        assert again['skipped'] == len(items)

        results = semantic_query('公司拖欠工资怎么办', doc_types=('case',), top_n=3)
        assert results, '相关判例应被召回'
        assert results[0]['type'] == '判例'
        assert '工资' in results[0]['title']
        assert 0 <= results[0]['similarity'] <= 1


def test_semantic_query_returns_empty_without_cache(app):
    from app.services.embedding_service import semantic_query, reset_provider

    reset_provider()
    with app.app_context():
        assert semantic_query('任意查询', doc_types=('case',)) == []
