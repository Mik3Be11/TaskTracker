from app.core.config import get_settings
from authlib.integrations.starlette_client import OAuth

settings = get_settings()
oauth = OAuth()

oauth.register(
    name="telegram",
    client_id=settings.telegram_client_id,
    client_secret=settings.telegram_client_secret,
    server_metadata_url=(
        "https://oauth.telegram.org/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid profile",
        "code_challenge_method": "S256",
    },
)