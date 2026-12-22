from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.api.routers.auth import router as auth_router
from app.api.routers.category import router as category_router
from app.api.routers.invitation import router as invitation_router
from app.api.routers.task import router as task_router
from app.api.routers.workspace import router as workspace_router
from app.core.config import get_settings
from app.api.dependencies import get_cache_backend
from app.db.session import get_db


settings = get_settings()


def _normalized_origin(value: str | None) -> str | None:
    if not value:
        return None

    parsed = urlsplit(value.strip())
    if not parsed.scheme or not parsed.netloc:
        return None

    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


app = FastAPI(
    title="TaskTracker API",
    description="Task and workspace management API",
    version="1.0.0",
    root_path=settings.api_root_path,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.oidc_session_secret,
    session_cookie="tasktracker_oidc",
    max_age=600,
    same_site="lax",
    https_only=settings.session_cookie_secure,
)

app.add_middleware(
    CORSMiddleware,
    allow_origin¶»§q«^