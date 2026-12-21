from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routers.category import router as category_router
from app.api.routers.task import router as task_router
from app.core.config import get_settings
from starlette.middleware.sessions import SessionMiddleware
from app.api.routers.auth import router as auth_router

app = FastAPI()
app.include_router(task_router)
app.include_router(category_router)
app.include_router(auth_router)

settings = get_settings()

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
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)