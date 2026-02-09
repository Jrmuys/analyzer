import httpx
from typing import Optional, Dict, List, Any
from app.core.config import get_settings
from app.core.rate_limiter import TokenBucketRateLimiter, RateLimitException
import asyncio
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class RedditClient:
    """Async Reddit API client with OAuth2 and rate limiting."""

    def __init__(self):
        self.settings = settings
        self.access_token: Optional[str] = None
        self.token_expires_at: float = 0
        self.rate_limiter = TokenBucketRateLimiter(
            rate_limit=settings.reddit_rate_limit,
            window_seconds=settings.reddit_window_seconds
        )
        self.base_url = "https://oauth.reddit.com"

    async def _get_access_token(self) -> str:
        """Obtain OAuth2 access token."""
        if self.access_token and self.token_expires_at > asyncio.get_event_loop().time():
            return self.access_token

        auth_url = "https://www.reddit.com/api/v1/access_token"
        auth = (self.settings.reddit_client_id,
                self.settings.reddit_client_secret)
        headers = {"User-Agent": self.settings.reddit_user_agent}
        data = {"grant_type": "client_credentials"}

        async with httpx.AsyncClient() as client:
            response = await client.post(auth_url, auth=auth, headers=headers, data=data)
            response.raise_for_status()
            token_data = response.json()

            self.access_token = token_data["access_token"]
            self.token_expires_at = asyncio.get_event_loop().time() + \
                token_data["expires_in"] - 60

            logger.info(
                f"Obtained new Reddit access token, expires in {token_data['expires_in']}s")
            return self.access_token

    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make rate-limited request to Reddit API."""
        await self.rate_limiter.acquire()

        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "User-Agent": self.settings.reddit_user_agent
        }

        url = f"{self.base_url}{endpoint}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=headers, params=params)

            # Update rate limiter from headers
            if "x-ratelimit-used" in response.headers:
                used = int(response.headers.get("x-ratelimit-used", 0))
                remaining = int(response.headers.get(
                    "x-ratelimit-remaining", 0))
                reset = int(response.headers.get("x-ratelimit-reset", 0))
                self.rate_limiter.update_from_headers(used, remaining, reset)

            if response.status_code == 429:
                retry_after = int(response.headers.get("retry-after", 60))
                logger.warning(f"Rate limited, waiting {retry_after}s")
                raise RateLimitException(
                    f"Rate limited, retry after {retry_after}s")

            response.raise_for_status()
            return response.json()

    async def get_user_overview(self, username: str, after: Optional[str] = None, limit: int = 100) -> Dict[str, Any]:
        """Fetch user's submissions and comments."""
        endpoint = f"/user/{username}/overview"
        params = {"limit": limit}
        if after:
            params["after"] = after

        return await self._make_request(endpoint, params)

    async def get_user_about(self, username: str) -> Dict[str, Any]:
        """Get user account information."""
        endpoint = f"/user/{username}/about"
        return await self._make_request(endpoint)

    async def fetch_user_history(self, username: str, max_items: Optional[int] = None) -> List[Dict[str, Any]]:
        """Fetch complete user history with pagination."""
        all_items = []
        after = None

        logger.info(f"Starting history fetch for user: {username}")

        while True:
            try:
                data = await self.get_user_overview(username, after=after)

                items = data.get("data", {}).get("children", [])
                if not items:
                    break

                all_items.extend(items)
                logger.info(
                    f"Fetched {len(items)} items, total: {len(all_items)}")

                if max_items and len(all_items) >= max_items:
                    all_items = all_items[:max_items]
                    break

                after = data.get("data", {}).get("after")
                if not after:
                    break

            except RateLimitException as e:
                logger.warning(f"Rate limit hit: {e}")
                raise

        logger.info(
            f"Completed history fetch for {username}: {len(all_items)} items")
        return all_items


# Global client instance
reddit_client = RedditClient()
