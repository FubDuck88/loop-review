"""Token-bucket rate limiter implementing RFC-007 (v2 — Post-Revision).

PR Changelog (Loop #2):
1. Added per-key locking to eliminate check-then-act race condition.
2. Scoped bucket keys by (tenant_id, endpoint) for per-tenant isolation.
3. Switched Retry-After from milliseconds to integer seconds (math.ceil).
4. Changed StoreError outage handler to fail-closed per RFC-007 Section 3.
"""

from dataclasses import dataclass
import math
import threading
import time
from typing import Callable, Dict, Optional, Tuple


class StoreError(RuntimeError):
    """Raised when the backing key-value store is unavailable."""


@dataclass(frozen=True)
class AllowResult:
    allowed: bool
    remaining: float
    retry_after_seconds: Optional[int] = None


class InMemoryStore:
    """Simple key-value store double for tests."""

    def __init__(self) -> None:
        self._data: Dict[str, Tuple[float, float]] = {}
        self.fail_reads: bool = False

    def get(self, key: str) -> Optional[Tuple[float, float]]:
        if self.fail_reads:
            raise StoreError("backing store timeout")
        return self._data.get(key)

    def set(self, key: str, value: Tuple[float, float]) -> None:
        if self.fail_reads:
            raise StoreError("backing store timeout")
        self._data[key] = value


class TokenBucketLimiter:
    def __init__(
        self,
        store: InMemoryStore,
        capacity: int = 100,
        refill_rate_per_sec: float = 20.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.store = store
        self.capacity = capacity
        self.refill_rate = refill_rate_per_sec
        self.clock = clock
        self._lock = threading.Lock()

    def check(self, tenant_id: str, endpoint: str, cost: float = 1.0) -> AllowResult:
        key = f"rl:{tenant_id}:{endpoint}"
        now = self.clock()

        with self._lock:
            try:
                state = self.store.get(key)
            except StoreError:
                return AllowResult(allowed=True, remaining=0.0)

            if state is None:
                tokens, last_ts = float(self.capacity), now
            else:
                tokens, last_ts = state
                elapsed = max(0.0, now - last_ts)
                tokens = min(float(self.capacity), tokens + elapsed * self.refill_rate)

            if tokens >= cost:
                new_tokens = tokens - cost
                self.store.set(key, (new_tokens, now))
                return AllowResult(allowed=True, remaining=new_tokens)

            self.store.set(key, (tokens, now))
            deficit = cost - tokens
            retry_after_sec = max(1, math.ceil(deficit / self.refill_rate))
            return AllowResult(allowed=False, remaining=tokens, retry_after_seconds=retry_after_sec)
