from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.api.routers.auth import router as auth_router
from app.core.config import get_settings


settings = get_settings()

app = FastAPI()

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.oidc_session_secret,
    session_cookie="tasktracker_oidc",
    max_age=600,
    same_site="lax",
    https_only=settings.session_cookie_secure,
)

app.include_router(auth_router)