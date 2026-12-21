from app.core.config import get_settings


def test_settings_accept_neon_storage_prefix_and_upstash_credentials(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv(
        "STORAGE_DATABASE_URL",
        "postgresql://user:password@ep-example-pooler.eu-central-1.aws.neon.tech/tasktracker",
    )
    monkeypatch.setenv(
        "STORAGE_UPSTASH_REDIS_REST_URL",
        "https://example.upstash.io",
    )
    monkeypatch.setenv("STORAGE_UPSTASH_REDIS_REST_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CLIENT_ID", "test-client")
    monkeypatch.setenv("TELEGRAM_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv(
        "TELEGRAM_REDIRECT_URI",
        "https://example.com/api/auth/telegram/callback",
    )
    monkeypatch.setenv("FRONTEND_URL", "https://example.com")
    monkeypatch.setenv("OIDC_SESSION_SECRET", "test-session-secret")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://example.com")
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv("VERCEL_GIT_COMMIT_REF", "wip/telegram-oidc")

    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.upstash_redis_rest_url == "https://example.upstash.io"
    assert settings.upstash_redis_rest_token == "test-token"
    assert settings.cache_key_prefix == "tasktracker:preview:wip/telegram-oidc"
