"""Unit tests for TokenBucketLimiter (v2)."""

import unittest
from rate_limiter import InMemoryStore, TokenBucketLimiter


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class TestTokenBucketLimiterV2(unittest.TestCase):
    def test_tenant_isolation_and_retry_after_seconds(self) -> None:
        clock = FakeClock()
        limiter = TokenBucketLimiter(InMemoryStore(), capacity=1, refill_rate_per_sec=2.0, clock=clock)

        self.assertTrue(limiter.check("tenant-a", "/charge").allowed)
        rejected = limiter.check("tenant-a", "/charge")
        self.assertFalse(rejected.allowed)
        self.assertEqual(rejected.retry_after_seconds, 1)

        # tenant-b must remain unaffected
        self.assertTrue(limiter.check("tenant-b", "/charge").allowed)


if __name__ == "__main__":
    unittest.main()
