import os
from dataclasses import dataclass
from functools import lru_cache

@dataclass(frozen=True)
class Settings:
    redis_url: str
    cache_ttl_seconds: int
    cache_tasks_key: str
    cache_categories_key: str
    database_url: str
    cors_allowed_origins: list[str]
    telegram_client_id: str
    telegram_client_secret: str
    telegram_redirect_uri: str
    frontend_url: str
    oidc_session_secret: str
    session_cookie_secure: bool

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        redis_url=os.getenv(
            "REDIS_URL",
            "redis://127.0.0.1:6379"
        ),
        cache_ttl_seconds=3600,
        cache_tasks_key="cache:tasks_list",
        cache_categories_key="cache:categories_key",
        cors_allowed_origins=os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:3000"
        ).split(","),
        telegram_client_id=os.environ["TELEGRAM_CLIENT_ID"],
        telegram_client_secret=os.environ["TELEGRAM_CLIENT_SECRET"],
        telegram_redirect_uri=os.environ["TELEGRAM_REDIRECT_URI"],
        frontend_url=os.environ["FRONTEND_URL"],
        oidc_session_secret=os.environ["OIDC_SESSION_SECRET"],
        session_cookie_secure=os.getenv(
            "SESSION_COOKIE_SECURE",
            False
        ).lower() == "true",
    )