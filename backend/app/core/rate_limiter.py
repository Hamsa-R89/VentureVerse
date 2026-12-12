"""Thread-safe sliding-window rate limiter for authentication endpoints."""

from __future__ import annotations

import math
import threading
import time
from collections import deque


class LoginRateLimiter:
    """In-memory sliding-window rate limiter for login attempts.

    Tracks failed login attempts per ``(client_ip, email)`` key and per ``client_ip``
    to mitigate credential stuffing and brute-force attacks.
    """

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
        """Record a failed login attempt for the given key."""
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
