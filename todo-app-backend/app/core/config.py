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

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:admin@127.0.0.1:5432/postgres"
        ),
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
    )