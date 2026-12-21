"""
限流工具（滑动窗口）

原实现的问题：
    user_requests = {} 是模块级字典，无锁、无过期清理：
        1. 多线程下 list 的读改写不是原子操作，计数会漏；
        2. 键只增不减，长期运行内存单调增长（用户越多越明显）；
        3. 只有单进程有效，部署多 worker 时限流形同虚设。

本实现：
    1. 进程内滑动窗口（deque + 时间戳），带锁；
    2. 定期回收过期键，并设置 max_keys 上限兜底；
    3. 配置 REDIS_URL 时自动切换为 Redis 有序集合实现，多进程/多实例共享计数；
    4. 对外统一提供 decision（是否放行、剩余次数、建议重试秒数），
       便于在响应头里回写 X-RateLimit-*，也便于单元测试注入时钟。
"""
import logging
import os
import threading
import time
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)

_DEFAULT_MAX_KEYS = 20000
_LIMITERS = {}
_LIMITERS_LOCK = threading.Lock()


@dataclass
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int
    key: str

    def headers(self):
        return {
            'X-RateLimit-Limit': str(self.limit),
            'X-RateLimit-Remaining': str(max(0, self.remaining)),
            'X-RateLimit-Reset': str(max(0, self.retry_after)),
        }


class BaseLimiter:
    enabled = True

    def __init__(self, name, limit, window, clock=None):
        self.name = name
        self.limit = max(1, int(limit))
        self.window = float(window)
        self._clock = clock or time.time

    def hit(self, key):
        raise NotImplementedError

    def reset(self):
        raise NotImplementedError

    def _decision(self, key, count, oldest):
        now = self._clock()
        allowed = count <= self.limit
        retry_after = 0
        if not allowed and oldest is not None:
            retry_after = max(1, int(round(self.window - (now - oldest))))
        return RateLimitDecision(
            allowed=allowed,
            limit=self.limit,
            remaining=self.limit - count,
            retry_after=retry_after,
            key=key,
        )


class MemoryLimiter(BaseLimiter):
    """进程内滑动窗口限流"""

    def __init__(self, name, limit, window, clock=None, max_keys=_DEFAULT_MAX_KEYS):
        super().__init__(name, limit, window, clock)
        self.max_keys = max_keys
        self._buckets = {}
        self._lock = threading.Lock()
        self._last_gc = self._clock()

    def hit(self, key):
        now = self._clock()
        with self._lock:
            self._maybe_gc(now)
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket
            self._trim(bucket, now)
            bucket.append(now)
            if len(self._buckets) > self.max_keys:
                self._enforce_cap()
            count = len(bucket)
            return self._decision(key, count, bucket[0] if bucket else None)

    def _trim(self, bucket, now):
        deadline = now - self.window
        while bucket and bucket[0] <= deadline:
            bucket.popleft()

    def _enforce_cap(self):
        """键数超上限时，按最近一次访问时间淘汰最旧的键，保证内存有上界"""
        overflow = len(self._buckets) - self.max_keys
        if overflow <= 0:
            return
        ordered = sorted(self._buckets.items(), key=lambda kv: kv[1][-1] if kv[1] else 0)
        for k, _ in ordered[:overflow]:
            self._buckets.pop(k, None)

    def _maybe_gc(self, now):
        if now - self._last_gc < self.window and len(self._buckets) <= self.max_keys:
            return
        deadline = now - self.window
        stale = [k for k, b in self._buckets.items() if not b or b[-1] <= deadline]
        for k in stale:
            self._buckets.pop(k, None)
        self._enforce_cap()
        self._last_gc = now

    def reset(self):
        with self._lock:
            self._buckets.clear()
            self._last_gc = self._clock()

    @property
    def size(self):
        with self._lock:
            return len(self._buckets)


class RedisLimiter(BaseLimiter):
    """
    Redis 滑动窗口（ZSET）
    key: rl:{name}:{key}，score 为毫秒时间戳，member 为毫秒-随机串
    """

    def __init__(self, name, limit, window, redis_client, clock=None):
        super().__init__(name, limit, window, clock)
        self.redis = redis_client

    def _redis_key(self, key):
        return f'rl:{self.name}:{key}'

    def hit(self, key):
        now = self._clock()
        redis_key = self._redis_key(key)
        member = f'{int(now * 1000)}-{id(now)}'
        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(redis_key, 0, (now - self.window) * 1000)
        pipe.zadd(redis_key, {member: now * 1000})
        pipe.zcard(redis_key)
        pipe.zrange(redis_key, 0, 0, withscores=True)
        pipe.expire(redis_key, int(self.window) + 1)
        results = pipe.execute()
        count = int(results[2])
        oldest = results[3][0][1] / 1000 if results[3] else None
        return self._decision(key, count, oldest)

    def reset(self):
        for redis_key in self.redis.scan_iter(match=f'rl:{self.name}:*'):
            self.redis.delete(redis_key)


class NoopLimiter(BaseLimiter):
    """限流关闭时的直通实现（便于压测与本地调试）"""

    def hit(self, key):
        return RateLimitDecision(True, self.limit, self.limit, 0, key)

    def reset(self):
        return None


def _enabled():
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            return bool(current_app.config.get('RATE_LIMIT_ENABLED', True))
    except Exception:
        pass
    import os
    return os.getenv('RATE_LIMIT_ENABLED', '1') == '1'


def _redis_client():
    try:
        from flask import current_app, has_app_context
        url = current_app.config.get('REDIS_URL') if has_app_context() else None
    except Exception:
        url = None
    import os
    url = url or os.getenv('REDIS_URL', '')
    if not url:
        return None
    try:
        import redis  # 可选依赖
        client = redis.Redis.from_url(url, socket_timeout=0.2, socket_connect_timeout=0.2)
        client.ping()
        return client
    except Exception as exc:
        logger.warning('Redis 不可用，回退到进程内限流: %s', exc)
        return None


def get_limiter(name, limit, window, clock=None):
    """按 (name, limit, window) 缓存限流器实例"""
    cache_key = (name, int(limit), float(window))
    with _LIMITERS_LOCK:
        limiter = _LIMITERS.get(cache_key)
        if limiter is not None:
            return limiter

        if not _enabled():
            limiter = NoopLimiter(name, limit, window, clock)
        else:
            client = _redis_client()
            if client is not None:
                limiter = RedisLimiter(name, limit, window, client, clock)
            else:
                limiter = MemoryLimiter(name, limit, window, clock)
        _LIMITERS[cache_key] = limiter
        return limiter


def reset_limiters():
    """测试用：清空所有限流器计数与实例缓存"""
    with _LIMITERS_LOCK:
        for limiter in _LIMITERS.values():
            try:
                limiter.reset()
            except Exception:
                pass
        _LIMITERS.clear()


def _trust_proxy_headers():
    """是否信任反向代理注入的 X-Forwarded-For（默认关闭）"""
    try:
        from flask import current_app, has_app_context
        if has_app_context():
            val = current_app.config.get('TRUST_PROXY_HEADERS')
            if val is not None:
                return bool(val)
    except Exception:  # pragma: no cover - 非 Flask 上下文
        pass
    return os.getenv('TRUST_PROXY_HEADERS', '0') == '1'


def client_ip(request):
    """取真实客户端 IP。

    默认只信任 socket 层的 remote_addr，防止攻击者伪造 X-Forwarded-For 轮换 IP
    绕过登录/注册限流；仅当部署在 Nginx 等反代之后、且反代已覆盖/清理 XFF 时，
    才通过 TRUST_PROXY_HEADERS=1 开启信任。
    """
    if _trust_proxy_headers():
        forwarded = request.headers.get('X-Forwarded-For', '')
        if forwarded:
            return forwarded.split(',')[0].strip()
    return request.remote_addr or 'unknown'


def rate_limit(name, limit, window, key_func=None):
    """
    路由限流装饰器
    用法：@rate_limit('login', limit=10, window=300)
    """
    def decorator(func):
        from functools import wraps

        @wraps(func)
        def wrapper(*args, **kwargs):
            from flask import request
            from app.utils.response import Result

            limiter = get_limiter(name, limit, window)
            key = key_func(request) if key_func else client_ip(request)
            decision = limiter.hit(key)
            if not decision.allowed:
                response = Result.error(
                    f'请求过于频繁，请 {decision.retry_after} 秒后再试', 429, http_status=True)
                response.headers['Retry-After'] = str(decision.retry_after)
                for header, value in decision.headers().items():
                    response.headers[header] = value
                return response
            return func(*args, **kwargs)

        return wrapper
    return decorator
