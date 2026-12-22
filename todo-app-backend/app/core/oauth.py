from app.core.config import Settings, get_settings
from authlib.integrations.starlette_client import OAuth


def create_oauth(settings: Settings) -> OAuth:
    client = OAuth()

    if settings.telegram_oauth_configured:
        client.register(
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

    return client


oauth = create_oauth(get_settings())
