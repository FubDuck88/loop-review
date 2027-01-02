"""Unit tests for TokenBucketLimiter (v1 — happy path only)."""

import unittest
from rate_limiter import InMemoryStore, TokenBucketLimiter


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class TestTokenBucketLimiter(unittest.TestCase):
    def test_allows_within_capacity_and_refills(self) -> None:
        clock = FakeClock()
        limiter = TokenBucketLimiter(InMemoryStore(), capacity=2, refill_rate_per_sec=1.0, clock=clock)

        self.assertTrue(limiter.check("tenant-a", "/charge").allowed)
        self.assertTrue(limiter.check("tenant-a", "/charge").allowed)
        self.assertFalse(limiter.check("tenant-a", "/charge").allowed)

        clock.advance(1.0)
        self.assertTrue(limiter.check("tenant-a", "/charge").allowed)


if __name__ == "__main__":
    unittest.main()
