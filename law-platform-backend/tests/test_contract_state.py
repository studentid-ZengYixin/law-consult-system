"""案件委托状态机测试：合法流转、非法跳转、终态不可变更"""
import pytest

from app.routes.contract import validate_status_transition

VALID_FLOWS = [
    ('pending', 'accepted'),
    ('pending', 'canceled'),
    ('accepted', 'processing'),
    ('accepted', 'canceled'),
    ('processing', 'completed'),
    ('processing', 'canceled'),
]


@pytest.mark.parametrize('current,new', VALID_FLOWS)
def test_valid_transitions(current, new):
    ok, message = validate_status_transition(current, new)
    assert ok is True
    assert message is None


INVALID_FLOWS = [
    ('pending', 'completed'),      # 不能跳过 accepted / processing
    ('pending', 'processing'),
    ('accepted', 'completed'),
    ('completed', 'canceled'),     # 终态不可回退
    ('canceled', 'processing'),
    ('accepted', 'accepted'),      # 不允许原地流转
    ('unknown', 'accepted'),       # 非法状态值
]


@pytest.mark.parametrize('current,new', INVALID_FLOWS)
def test_invalid_transitions(current, new):
    ok, message = validate_status_transition(current, new)
    assert ok is False
    assert message
