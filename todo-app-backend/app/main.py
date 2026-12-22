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


def _request_origin(request: Request) -> str | None:
    forwarded_proto = request.headers.get("x-forwarded-proto")
    forwarded_host = request.headers.get("x-forwarded-host")

    scheme = (
        forwarded_proto.split(",", 1)[0].strip()
        if forwarded_proto
        else request.url.scheme
    )
    host = (
        forwarded_host.split(",", 1)[0].strip()
        if forwarded_host
        else request.headers.get("host", request.url.netloc)
    )

    return _normalized_origin(f"{scheme}://{host}")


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
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(task_router)
app.include_router(category_router)
app.include_router(workspace_router)
app.include_router(invitation_router)


@app.middleware("http")
async def validate_request_origin(
        request: Request,
        call_next,
):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        raw_origin = request.headers.get("origin")

        if raw_origin is not None:
            origin = _normalized_origin(raw_origin)
            allowed_origins = {
                _normalized_origin(value)
                for value in settings.cors_allowed_origins
            }
            allowed_origins.add(_request_origin(request))

            if origin is None or origin not in allowed_origins:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Request origin is not allowed"},
                )

    return await call_next(request)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["Health"])
def readiness_check(
        db: Session = Depends(get_db),
        cache=Depends(get_cache_backend),
) -> JSONResponse:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "unavailable",
                "cache": "unknown",
            },
        )

    try:
        cache_is_available = cache.redis.ping()
    except Exception:
        cache_is_available = False

    if not cache_is_available:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "ok",
                "cache": "unavailable",
            },
        )

    return JSONResponse(
        status_code=200,
        content={
            "status": "ready",
            "database": "ok",
            "cache": "ok",
        },
    )
