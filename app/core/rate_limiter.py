import time
from typing import Optional
from collections import deque
import asyncio


class TokenBucketRateLimiter:
    """Rate limiter using token bucket algorithm for Reddit API."""

    def __init__(self, rate_limit: int = 100, window_seconds: int = 600):
        self.rate_limit = rate_limit
        self.window_seconds = window_seconds
        self.tokens = rate_limit
        self.last_update = time.time()
        self.lock = asyncio.Lock()
        self.requests = deque()

    async def acquire(self):
        """Wait until a token is available."""
        async with self.lock:
            now = time.time()

            # Remove requests outside the rolling window
            while self.requests and now - self.requests[0] > self.window_seconds:
                self.requests.popleft()

            # Check if we're at the limit
            if len(self.requests) >= self.rate_limit:
                oldest_request = self.requests[0]
                wait_time = self.window_seconds - (now - oldest_request)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    return await self.acquire()

            self.requests.append(now)

    def update_from_headers(self, used: int, remaining: int, reset: int):
        """Update rate limiter state from Reddit response headers."""
        now = time.time()
        if reset > now:
            self.tokens = remaining


class RateLimitException(Exception):
    """Exception raised when rate limit is exceeded."""
    pass
