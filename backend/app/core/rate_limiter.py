"""Distributed Redis-backed and in-memory sliding-window rate limiters."""

from __future__ import annotations

import logging
import math
import threading
import time
import uuid
from collections import deque
from typing import Any, Protocol

import redis
from redis.exceptions import RedisError

from app.core.config import Settings
from app.core.exceptions import RateLimiterUnavailableError

logger = logging.getLogger(__name__)

# Atomic Redis Lua script: prune expired entries, count remaining, and compute retry_after_ms.
_CHECK_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local max_attempts = tonumber(ARGV[3])
local cutoff = now_ms - window_ms

redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)
local count = redis.call('ZCARD', key)
if count >= max_attempts then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_ms = window_ms
    if oldest and oldest[2] then
        retry_ms = math.max(1000, window_ms - (now_ms - tonumber(oldest[2])))
    end
    return {0, retry_ms}
end
return {1, 0}
"""

# Atomic Redis Lua script: prune expired entries, record attempt, and refresh key TTL.
_RECORD_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local member = ARGV[3]
local cutoff = now_ms - window_ms

redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)
redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms + 1000)
return 1
"""


class RateLimiter(Protocol):
    """Protocol implemented by both RedisRateLimiter and InMemoryRateLimiter."""

    max_attempts: int
    window_seconds: int

    def check_allowed(self, key: str) -> tuple[bool, int]:
        """Return ``(is_allowed, retry_after_seconds)`` for the given key."""
        ...

    def record_failure(self, key: str) -> None:
        """Record an attempt/request for the given key."""
        ...

    def reset(self, key: str | None = None) -> None:
        """Clear recorded attempts for a single key or all keys."""
        ...


class InMemoryRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter (local development & unit tests)."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check_allowed(self, key: str) -> tuple[bool, int]:
        """Return ``(is_allowed, retry_after_seconds)`` for the given key."""
        now = time.monotonic()
        with self._lock:
            bucket = self._attempts.get(key)
            if not bucket:
                return True, 0
            self._prune(bucket, now)
            if len(bucket) >= self.max_attempts:
                retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
                return False, retry_after
            return True, 0

    def record_failure(self, key: str) -> None:
        """Record a failed attempt or request for the given key."""
        now = time.monotonic()
        with self._lock:
            bucket = self._attempts.setdefault(key, deque())
            self._prune(bucket, now)
            bucket.append(now)

    def reset(self, key: str | None = None) -> None:
        """Clear recorded attempts for a single key or all keys."""
        with self._lock:
            if key is None:
                self._attempts.clear()
            else:
                self._attempts.pop(key, None)


class RedisRateLimiter:
    """Multi-worker distributed Redis sliding-window rate limiter with fail-closed auth protection."""

    def __init__(
        self,
        *,
        redis_url: str | None = None,
        client: Any | None = None,
        key_prefix: str = "vv:rl:",
        max_attempts: int = 5,
        window_seconds: int = 60,
        socket_timeout: float = 1.5,
        fail_closed: bool = True,
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.key_prefix = key_prefix
        self.fail_closed = fail_closed
        if client is not None:
            self._client: Any = client
        elif redis_url:
            self._client = redis.Redis.from_url(
                redis_url,
                socket_timeout=socket_timeout,
                socket_connect_timeout=socket_timeout,
                decode_responses=True,
            )
        else:
            self._client = None

    def _redis_key(self, key: str) -> str:
        return f"{self.key_prefix}{key}"

    def _handle_redis_error(self, op: str, exc: Exception) -> None:
        logger.error("Redis rate limiter %s failed (%s)", op, exc.__class__.__name__)
        if self.fail_closed:
            raise RateLimiterUnavailableError(
                "Distributed rate-limiting backend is unavailable; request rejected to preserve security."
            ) from exc

    def check_allowed(self, key: str) -> tuple[bool, int]:
        """Atomically check sliding-window quota in Redis; fails closed if Redis is unreachable."""
        if self._client is None:
            self._handle_redis_error("check_allowed", RuntimeError("Redis client not configured"))
            return True, 0
        now_ms = int(time.time() * 1000)
        window_ms = self.window_seconds * 1000
        try:
            result = self._client.eval(
                _CHECK_SLIDING_WINDOW_LUA,
                1,
                self._redis_key(key),
                now_ms,
                window_ms,
                self.max_attempts,
            )
            allowed = int(result[0]) == 1
            retry_ms = int(result[1])
            retry_after = max(1, math.ceil(retry_ms / 1000)) if not allowed else 0
            return allowed, retry_after
        except (RedisError, TimeoutError, OSError) as exc:
            self._handle_redis_error("check_allowed", exc)
            return True, 0

    def record_failure(self, key: str) -> None:
        """Atomically record a request/failure in Redis sliding window."""
        if self._client is None:
            self._handle_redis_error("record_failure", RuntimeError("Redis client not configured"))
            return
        now_ms = int(time.time() * 1000)
        window_ms = self.window_seconds * 1000
        member = f"{now_ms}:{uuid.uuid4().hex[:8]}"
        try:
            self._client.eval(
                _RECORD_SLIDING_WINDOW_LUA,
                1,
                self._redis_key(key),
                now_ms,
                window_ms,
                member,
            )
        except (RedisError, TimeoutError, OSError) as exc:
            self._handle_redis_error("record_failure", exc)

    def reset(self, key: str | None = None) -> None:
        """Clear a single Redis rate-limit key (or all keys under prefix)."""
        if self._client is None:
            return
        try:
            if key is not None:
                self._client.delete(self._redis_key(key))
            else:
                for match in self._client.scan_iter(match=f"{self.key_prefix}*"):
                    self._client.delete(match)
        except (RedisError, TimeoutError, OSError) as exc:
            logger.warning("Redis rate limiter reset skipped (%s)", exc.__class__.__name__)


def create_rate_limiter(
    settings: Settings,
    *,
    key_prefix: str,
    max_attempts: int,
    window_seconds: int,
    fail_closed: bool = True,
) -> RateLimiter:
    """Construct either RedisRateLimiter or InMemoryRateLimiter based on application settings."""
    use_redis = settings.rate_limit_backend == "redis" or (
        settings.is_production and settings.redis_url is not None
    )
    if use_redis:
        raw_url = settings.redis_url.get_secret_value().strip() if settings.redis_url else None
        return RedisRateLimiter(
            redis_url=raw_url,
            key_prefix=key_prefix,
            max_attempts=max_attempts,
            window_seconds=window_seconds,
            socket_timeout=settings.redis_socket_timeout_seconds,
            fail_closed=fail_closed,
        )
    return InMemoryRateLimiter(max_attempts=max_attempts, window_seconds=window_seconds)


# Backward-compatible alias used by existing Phase 2 unit tests
LoginRateLimiter = InMemoryRateLimiter
