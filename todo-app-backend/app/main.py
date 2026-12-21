from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from app.api.routers.auth import router as auth_router
from app.api.routers.category import router as category_router
from app.api.routers.invitation import router as invitation_router
from app.api.routers.task import router as task_router
from app.api.routers.workspace import router as workspace_router
from app.core.config import get_settings

settings = get_settings()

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
        origin = request.headers.get("origin")

        if (
            origin is not None
            and origin.rstrip("/") not in settings.cors_allowed_origins
        ):
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Request origin is not allowed",
                },
            )

    return await call_next(request)

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}