import os

from dataclasses import dataclass
from functools import lru_cache


def _get_required_env(name: str) -> str:
    value = os.getenv(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Environment variable {name} is required"
        )

    return value.strip()


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    normalized = value.strip().lower()

    if normalized in ("true", "1", "yes", "on"):
        return True

    if normalized in ("false", "0", "no", "off"):
        return False

    raise ValueError(
        f"Environment variable {name} must be a boolean"
    )


@dataclass(frozen=True)
class Settings:
    database_url: str
    redis_url: str

    cache_ttl_seconds: int
    cache_key_prefix: str
    cache_tasks_key: str
    cache_categories_key: str

    cors_allowed_origins: list[str]

    telegram_client_id: str | None
    telegram_client_secret: str | None
    telegram_redirect_uri: str

    frontend_url: str
    oidc_session_secret: str
    session_cookie_secure: bool

    api_root_path: str
    upstash_redis_rest_url: str | None
    upstash_redis_rest_token: str | None

    @property
    def telegram_oauth_configured(self) -> bool:
        return bool(self.telegram_client_id and self.telegram_client_secret)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    cors_origins = [
        origin.strip().rstrip("/")
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]

    if "*" in cors_origins:
        raise ValueError(
            "Wildcard CORS origins are not allowed with credentials"
        )

    cache_ttl_seconds = int(
        os.getenv("CACHE_TTL_SECONDS", "3600")
    )

    if cache_ttl_seconds <= 0:
        raise ValueError("CACHE_TTL_SECONDS must be positive")

    # Support the direct Upstash names, Vercel's STORAGE_ prefix, and
    # legacy Vercel KV aliases. The application always uses the REST client
    # in serverless deployments.
    is_vercel = os.getenv("VERCEL") == "1"
    vercel_environment = (
        os.getenv("VERCEL_ENV", "preview").strip().lower()
        if is_vercel else ""
    )

    telegram_client_id = os.getenv("TELEGRAM_CLIENT_ID", "").strip() or None
    telegram_client_secret = os.getenv("TELEGRAM_CLIENT_SECRET", "").strip() or None
    if bool(telegram_client_id) != bool(telegram_client_secret):
        raise RuntimeError(
            "TELEGRAM_CLIENT_ID and TELEGRAM_CLIENT_SECRET must be configured together"
        )
    if not telegram_client_id and not (is_vercel and vercel_environment == "preview"):
        raise RuntimeError("Telegram OIDC credentials are required outside Preview")

    upstash_url = (
        os.getenv("UPSTASH_REDIS_REST_URL")
        or os.getenv("STORAGE_UPSTASH_REDIS_REST_URL")
        or os.getenv("KV_REST_API_URL")
        or os.getenv("STORAGE_KV_REST_API_URL")
        or ""
    ).strip() or None
    upstash_token = (
        os.getenv("UPSTASH_REDIS_REST_TOKEN")
        or os.getenv("STORAGE_UPSTASH_REDIS_REST_TOKEN")
        or os.getenv("KV_REST_API_TOKEN")
        or os.getenv("STORAGE_KV_REST_API_TOKEN")
        or ""
    ).strip() or None

    if bool(upstash_url) != bool(upstash_token):
        raise ValueError(
            "Upstash REST URL and token must be configured together"
        )

    if is_vercel and not (upstash_url and upstash_token):
        raise RuntimeError(
            "Upstash Redis REST credentials are required on Vercel. "
            "Configure KV_REST_API_URL and KV_REST_API_TOKEN."
        )

    # Neon Vercel Marketplace can prefix provider variables with STORAGE_.
    # Prefer the conventional name when present, then accept the integration
    # aliases so deployments do not need to duplicate database credentials.
    database_url = (
        os.getenv("DATABASE_URL")
        or os.getenv("STORAGE_DATABASE_URL")
        or os.getenv("STORAGE_POSTGRES_URL")
        or os.getenv("POSTGRES_URL")
        or ""
    ).strip()

    if not database_url:
        raise RuntimeError(
            "Environment variable DATABASE_URL or STORAGE_DATABASE_URL is required"
        )

    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
    elif database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]

    cache_namespace = (
        os.getenv("CACHE_NAMESPACE", "tasktracker").strip().strip(":")
        or "tasktracker"
    )
    if is_vercel:
        runtime_environment = vercel_environment or "preview"
        cache_key_prefix = f"{cache_namespace}:{runtime_environment}"
        if runtime_environment != "production":
            branch = (
                os.getenv("VERCEL_GIT_COMMIT_REF")
                or os.getenv("VERCEL_URL")
                or "preview"
            ).strip()
            cache_key_prefix = f"{cache_key_prefix}:{branch}"
    else:
        cache_key_prefix = f"{cache_namespace}:local"

    return Settings(
        database_url=database_url,

        redis_url=os.getenv(
            "REDIS_URL",
            "redis://127.0.0.1:6379",
        ),

        cache_ttl_seconds=cache_ttl_seconds,
        cache_key_prefix=cache_key_prefix,
        cache_tasks_key=os.getenv(
            "CACHE_TASKS_KEY",
            "cache:tasks_list",
        ),
        cache_categories_key=os.getenv(
            "CACHE_CATEGORIES_KEY",
            "cache:categories_list",
        ),

        cors_allowed_origins=cors_origins,

        telegram_client_id=telegram_client_id,
        telegram_client_secret=telegram_client_secret,
        telegram_redirect_uri=_get_required_env(
            "TELEGRAM_REDIRECT_URI"
        ),

        frontend_url=_get_required_env(
            "FRONTEND_URL"
        ).rstrip("/"),

        oidc_session_secret=_get_required_env(
            "OIDC_SESSION_SECRET"
        ),

        session_cookie_secure=_get_bool_env(
            "SESSION_COOKIE_SECURE",
            default=is_vercel,
        ),
        api_root_path=os.getenv(
            "API_ROOT_PATH",
            "/api" if is_vercel else "",
        ).strip().rstrip("/"),
        upstash_redis_rest_url=upstash_url,
        upstash_redis_rest_token=upstash_token,
    )