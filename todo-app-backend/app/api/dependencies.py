from datetime import UTC, datetime
from functools import lru_cache

from fastapi import Depends, Request, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.core.security import SESSION_COOKIE_NAME, hash_session_token
from app.db.session import get_db
from app.models.task import TaskORM
from app.models.user import UserORM
from app.models.user_session import UserSessionORM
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

def get_current_user(
        request: Request,
        db: Session = Depends(get_db),
) -> UserORM:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )
    user_session = db.scalars(
        select(TaskORM).where(
            UserSessionORM.token_hash == hash_session_token(raw_token),
            UserSessionORM.revoked_at.is_(None),
            UserSessionORM.expires_at > datetime.now(UTC),
        )
    )

    if user_session is None:
        raise HTTPException(
            status_code=401,
            detail="Session is invalid or expired",
        )

    user = db.get(UserORM, user_session.user_id)
    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )
    return user