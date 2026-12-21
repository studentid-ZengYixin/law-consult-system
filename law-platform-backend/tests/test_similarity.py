"""四层加权相似度算法单测：覆盖边界、单调性与可配置权重"""
import pytest

from app.routes import case as case_module


def test_identical_text_scores_full_marks():
    text = '某公司拖欠员工工资五个月，员工申请劳动仲裁后诉至法院要求支付工资。'
    total, kw, sem, elem, ft = case_module.calculate_law_similarity(text, text, ft_score=45)
    assert total == pytest.approx(100.0, abs=0.5)
    assert sem > 0 and kw > 0 and elem > 0
    assert ft == pytest.approx(30.0, abs=0.5)  # FULLTEXT 拉满时的分值为 30


def test_total_is_bounded_and_weights_sum_to_one():
    weights = case_module.get_similarity_weights()
    assert sum(weights.values()) == pytest.approx(1.0)
    total, *_ = case_module.calculate_law_similarity('离婚财产分割', '交通事故赔偿', ft_score=100)
    assert 0 <= total <= 100


def test_unrelated_texts_score_low():
    total, *_ = case_module.calculate_law_similarity('商标侵权纠纷', '劳动争议加班费', ft_score=0)
    assert total < 20


def test_empty_text_returns_zero():
    total, *_ = case_module.calculate_law_similarity('', '', ft_score=0)
    assert total == 0.0


def test_semantic_layer_monotonic_with_overlap():
    base = '公司拖欠工资不发，员工要求支付加班费和赔偿金'
    near = '公司拖欠工资，员工要求加班费'
    far = '交通事故追尾，保险公司赔付维修费'
    near_score = case_module.cosine_similarity(base, near)
    far_score = case_module.cosine_similarity(base, far)
    assert near_score > far_score


def test_keyword_similarity_uses_legal_dictionary():
    a = '劳动合同 加班费 经济补偿'
    b = '劳动合同 加班费'
    assert case_module.calculate_keyword_similarity(a, b) > 0
    assert case_module.calculate_keyword_similarity(a, '') == 0


def test_element_similarity_extracts_case_elements():
    a = '原告张某与被告某公司就工资支付发生争议'
    b = '原告李某与被告某企业就加班费发生争议'
    assert case_module.calculate_element_similarity(a, b) > 0


def test_weights_are_configurable():
    original = dict(case_module.DEFAULT_WEIGHTS)
    try:
        case_module.set_similarity_weights(
            {'keyword': 0.5, 'semantic': 0.2, 'element': 0.1, 'fulltext': 0.2})
        text = '劳动合同纠纷，公司拖欠工资'
        _, kw1, sem1, _, _ = case_module.calculate_law_similarity(text, text, ft_score=30)
        case_module.set_similarity_weights(
            {'keyword': 0.1, 'semantic': 0.6, 'element': 0.1, 'fulltext': 0.2})
        _, kw2, sem2, _, _ = case_module.calculate_law_similarity(text, text, ft_score=30)
        assert kw1 > kw2
        assert sem2 > sem1
    finally:
        case_module.DEFAULT_WEIGHTS = original


def test_set_weights_rejects_invalid_sum():
    with pytest.raises(ValueError):
        case_module.set_similarity_weights(
            {'keyword': 0.5, 'semantic': 0.5, 'element': 0.5, 'fulltext': 0.5})
