"""限流器单测：滑动窗口计数、过期回收、并发安全、重试时间"""
import threading
import time

from app.utils.rate_limit import MemoryLimiter, NoopLimiter


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_allows_up_to_limit_then_blocks():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=3, window=60, clock=clock)

    assert [limiter.hit('u1').allowed for _ in range(3)] == [True, True, True]
    blocked = limiter.hit('u1')
    assert blocked.allowed is False
    assert blocked.remaining < 0 or blocked.remaining == 0
    assert blocked.retry_after >= 1


def test_window_expiry_restores_capacity():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=2, window=10, clock=clock)

    limiter.hit('u1')
    limiter.hit('u1')
    assert limiter.hit('u1').allowed is False

    clock.advance(10.5)
    assert limiter.hit('u1').allowed is True


def test_keys_are_isolated():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=1, window=60, clock=clock)
    assert limiter.hit('a').allowed
    assert limiter.hit('b').allowed
    assert limiter.hit('a').allowed is False


def test_stale_keys_are_garbage_collected():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=5, window=1, clock=clock, max_keys=100)

    for i in range(50):
        limiter.hit(f'user-{i}')
    assert limiter.size == 50

    clock.advance(2)
    limiter.hit('trigger-gc')
    assert limiter.size <= 2  # 过期键被回收，只剩触发键（可能含少量边界键）


def test_max_keys_cap_prevents_unbounded_growth():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=5, window=1000, clock=clock, max_keys=10)
    for i in range(100):
        limiter.hit(f'user-{i}')
    assert limiter.size <= 10


def test_concurrent_hits_count_exactly():
    limiter = MemoryLimiter('t', limit=10, window=60)
    allowed = []

    def worker():
        allowed.append(limiter.hit('same-key').allowed)

    threads = [threading.Thread(target=worker) for _ in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert allowed.count(True) == 10


def test_noop_limiter_always_allows():
    limiter = NoopLimiter('t', limit=1, window=1)
    assert all(limiter.hit('k').allowed for _ in range(100))


def test_reset_clears_state():
    clock = FakeClock()
    limiter = MemoryLimiter('t', limit=1, window=60, clock=clock)
    limiter.hit('k')
    assert limiter.hit('k').allowed is False
    limiter.reset()
    assert limiter.hit('k').allowed is True
