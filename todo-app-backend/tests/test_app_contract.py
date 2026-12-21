import os

# Importing the ASGI application validates the production configuration contract.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tasktracker",
)
os.environ.setdefault("TELEGRAM_CLIENT_ID", "ci-telegram-client")
os.environ.setdefault("TELEGRAM_CLIENT_SECRET", "ci-telegram-secret")
os.environ.setdefault(
    "TELEGRAM_REDIRECT_URI",
    "http://localhost:8080/auth/telegram/callback",
)
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("OIDC_SESSION_SECRET", "ci-only-signing-secret-" + "x" * 40)
os.environ.setdefault("SESSION_COOKIE_SECURE", "false")
os.environ.setdefault("API_ROOT_PATH", "")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")

from app.main import app  # noqa: E402


def test_application_openapi_contains_primary_api_groups():
    paths = app.openapi()["paths"]

    expected_paths = {
        "/health",
        "/health/ready",
        "/auth/me",
        "/tasks",
        "/categories",
        "/workspaces",
        "/workspaces/members",
        "/invitations",
        "/invitations/accept",
    }

    assert expected_paths.issubset(paths.keys())
