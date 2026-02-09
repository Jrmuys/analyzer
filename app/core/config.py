from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Reddit API
    reddit_client_id: str
    reddit_client_secret: str
    reddit_user_agent: str

    # Gemini API
    gemini_api_key: str

    # Database
    database_url: str

    # Redis
    redis_url: str

    # Application
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    environment: str = "development"

    # Rate limiting
    reddit_rate_limit: int = 100  # requests per minute
    reddit_window_seconds: int = 600  # 10-minute rolling window

    # Retention policy
    content_retention_hours: int = 48

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
