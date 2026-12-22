from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings
from app.core.oauth import create_oauth
from app.main import app


def _set_preview_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tasktracker",
    )
    monkeypatch.setenv("STORAGE_KV_REST_API_URL", "https://redis.example.test")
    monkeypatch.setenv("STORAGE_KV_REST_API_TOKEN", "preview-test-token")
    monkeypatch.setenv(
        "TELEGRAM_REDIRECT_URI",
        "https://preview.example.test/api/auth/telegram/callback",
    )
    monkeypatch.setenv("FRONTEND_URL", "https://preview.example.test")
    monkeypatch.setenv(
        "OIDC_SESSION_SECRET",
        "preview-test-session-secret-" + "x" * 40,
    )
    monkeypatch.delenv("TELEGRAM_CLIENT_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_CLIENT_SECRET", raising=False)


def test_preview_can_start_without_telegram_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_preview_environment(monkeypatch)
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.telegram_client_id is None
        assert settings.telegram_client_secret is None
        assert settings.telegram_oauth_configured is False
        assert create_oauth(settings).create_client("telegram") is None
    finally:
        get_settings.cache_clear()


def test_preview_rejects_partial_telegram_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_preview_environment(monkeypatch)
    monkeypatch.setenv("TELEGRAM_CLIENT_ID", "preview-client")
    get_settings.cache_clear()
    try:
        with pytest.raises(
            RuntimeError,
            match="must be configured together",
        ):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_production_still_requires_telegram_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_preview_environment(monkeypatch)
    monkeypatch.setenv("VERCEL_ENV", "production")
    get_settings.cache_clear()
    try:
        with pytest.raises(
            RuntimeError,
            match="required outside Preview",
        ):
            get_settings()
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    "path",
    [
        "/auth/telegram/login",
        "/auth/telegram/callback",
    ],
)
def test_telegram_auth_routes_return_503_when_oauth_is_disabled(
    monkeypatch: pytest.MonkeyPatch,
    path: str,
) -> None:
    from app.api.routers import auth as auth_routes

    class PreviewSettings:
        telegram_oauth_configured = False

    monkeypatch.setattr(
        auth_routes,
        "get_settings",
        lambda: PreviewSettings(),
    )
    response = TestClient(app).get(path)
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]
