"""Token bucket rate limiter for external API calls."""

import asyncio
import time


class RateLimiter:
    """Async token bucket rate limiter."""

    def __init__(self, rate: float, burst: int = 1):
        """Initialize rate limiter.

        Args:
            rate: Tokens per second to add.
            burst: Maximum tokens (burst capacity).
        """
        self.rate = rate
        self.burst = burst
        self._tokens = burst
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self):
        """Wait until a token is available."""
        async with self._lock:
            while True:
                self._refill()
                if self._tokens >= 1:
                    self._tokens -= 1
                    return
                # Wait for next token
                wait_time = (1 - self._tokens) / self.rate
                await asyncio.sleep(wait_time)

    def _refill(self):
        """Add tokens based on elapsed time."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
        self._last_refill = now
