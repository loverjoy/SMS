"""Persistent rate limiting with optional Redis backend."""

import time
from typing import Optional


class RateLimiter:
    """Rate limiter that uses Redis when available, otherwise in-memory storage."""

    MAX_ATTEMPTS = 5
    WINDOW_SECONDS = 300

    def __init__(self, redis_url: Optional[str] = None):
        self._memory: dict[str, list[float]] = {}
        self._redis = None
        if redis_url:
            try:
                import redis
                client = redis.from_url(redis_url, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    @property
    def backend(self) -> str:
        return "redis" if self._redis else "memory"

    def _memory_attempts(self, key: str) -> list[float]:
        now = time.time()
        attempts = [t for t in self._memory.get(key, []) if now - t < self.WINDOW_SECONDS]
        self._memory[key] = attempts
        return attempts

    def is_rate_limited(self, key: str) -> bool:
        if self._redis:
            try:
                count = self._redis.get(f"rate:{key}")
                return count is not None and int(count) >= self.MAX_ATTEMPTS
            except Exception:
                pass
        return len(self._memory_attempts(key)) >= self.MAX_ATTEMPTS

    def record_failure(self, key: str) -> None:
        if self._redis:
            try:
                count = self._redis.incr(f"rate:{key}")
                if count == 1:
                    self._redis.expire(f"rate:{key}", self.WINDOW_SECONDS)
                return
            except Exception:
                pass
        self._memory.setdefault(key, []).append(time.time())

    def clear(self, key: str) -> None:
        if self._redis:
            try:
                self._redis.delete(f"rate:{key}")
            except Exception:
                pass
        self._memory.pop(key, None)


_limiter: Optional[RateLimiter] = None


def init_rate_limiter(redis_url: Optional[str] = None) -> RateLimiter:
    global _limiter
    _limiter = RateLimiter(redis_url)
    return _limiter


def get_rate_limiter() -> RateLimiter:
    if _limiter is None:
        return init_rate_limiter()
    return _limiter
