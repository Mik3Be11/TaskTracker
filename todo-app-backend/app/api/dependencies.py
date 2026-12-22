from datetime import UTC, datetime
from functools import lru_cache

from fastapi import Depends, Request, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.core.security import SESSION_COOKIE_NAME, hash_session_token
from app.db.session import get_db
from app.models.user import UserORM
from app.models.user_session import UserSessionORM
from app.services.category import CategoryService
from app.services.task import TaskService
from app.core.config import get_settings

from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM

from app.services.workspace import WorkspaceService
from app.services.invitation import InvitationService

@lru_cache(maxsize=1)
def get_cache_backend() -> RedisCacheBackend:
    settings = get_settings()

    return RedisCacheBackend(
        redis_url=settings.redis_url,
        cache_ttl_seconds=settings.cache_ttl_seconds,
        upstash_rest_url=settings.upstash_redis_rest_url,
        upstash_rest_token=settings.upstash_redis_rest_token,
        key_prefix=settings.cache_key_prefix,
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
        task_cache_key=settings.cache_tasks_key,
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
    user_session = db.scalar(
        select(UserSessionORM).where(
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

def get_current_workspace(
        workspace_id: str | None = Header(
            default=None,
            alias="X-Workspace-ID",
        ),
        current_user: UserORM = Depends(get_current_user),
        db: Session = Depends(get_db),
) -> WorkspaceMemberORM:
    statement = (
        select(WorkspaceMemberORM)
        .join(
            WorkspaceORM,
            WorkspaceORM.id == WorkspaceMemberORM.workspace_id,
        )
        .where(
            WorkspaceMemberORM.user_id == current_user.id,
        )
    )

    if workspace_id is None:
        statement = statement.where(
            WorkspaceORM.kind == "personal",
            WorkspaceORM.created_by_id == current_user.id,
        )
    else:
        statement = statement.where(
            WorkspaceMemberORM.workspace_id == workspace_id,
        )

    membership = db.scalar(statement)

    if membership is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found",
        )

    return membership

def require_workspace_manager(
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
) -> WorkspaceMemberORM:
    if current_membership.role not in ("owner", "manager"):
        raise HTTPException(
            status_code=403,
            detail="Insufficient workspace permissions",
        )

    return current_membership

def get_workspace_service(
        db: Session = Depends(get_db),
        cache: RedisCacheBackend = Depends(get_cache_backend),
) -> WorkspaceService:
    settings = get_settings()
    return WorkspaceService(
        db=db,
        cache=cache,
        task_cache_key=settings.cache_tasks_key,
        categories_cache_key=settings.cache_categories_key,
    )

def get_invitation_service(
        db: Session = Depends(get_db),
) -> InvitationService:
    return InvitationService(db=db)

def require_workspace_owner(
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
) -> WorkspaceMemberORM:
    if current_membership.role != "owner":
        raise HTTPException(
            status_code=403,
            detail="Only the workspace owner can perform this action",
        )

    return current_membership