from functools import lru_cache

from fastapi import Depends
from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.db.session import get_db
from app.services.category import CategoryService
from app.services.task import TaskService
from app.core.config import get_settings

@lru_cache(maxsize=1)
def get_cache_backend() -> RedisCacheBackend:
    settings = get_settings()
    return RedisCacheBackend(
        redis_url=settings.redis_url,
        cache_ttl_seconds=settings.cache_ttl_seconds,
    )

def get_task_service(
        db:Session = Depends(get_db),
        cache: RedisCacheBackend = Depends(get_cache_backend),
) -> TaskService:
    settings = get_settings()
    return TaskService(
        db=db,
        cache=cache,
        cache_key=settings.cache_tasks_key,
    )

def get_category_service(
        db:Session = Depends(get_db),
        cache: RedisCacheBackend = Depends(get_cache_backend),
) -> CategoryService:
    settings = get_settings()
    return CategoryService(
        db = db,
        cache=cache,
        cache_key=settings.cache_categories_key,
    )