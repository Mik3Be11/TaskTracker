import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.oauth import oauth
from app.core.security import (
    SESSION_COOKIE_NAME,
    SESSION_LIFETIME,
)
from app.db.session import get_db
from app.models.user import UserORM
from app.schemas.user import UserSchema, UserUpdateSchema
from app.services.auth import AuthService


logger = logging.getLogger(__name__)


def _require_telegram_oauth():
    settings = get_settings()
    if not settings.telegram_oauth_configured:
        raise HTTPException(
            status_code=503,
            detail="Telegram sign-in is not configured for this Preview deployment",
        )
    return settings

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.get("/telegram/login", include_in_schema=False)
async def telegram_login(request: Request):
    settings = _require_telegram_oauth()
    telegram = oauth.create_client("telegram")

    return await telegram.authorize_redirect(
        request,
        settings.telegram_redirect_uri,
    )


@router.get("/telegram/callback", include_in_schema=False)
async def telegram_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_telegram_oauth()
    telegram = oauth.create_client("telegram")

    try:
        token = await telegram.authorize_access_token(request)
    except Exception as exc:
        logger.exception("Telegram OIDC callback failed")
        raise HTTPException(
            status_code=401,
            detail="Telegram authorization failed",
        ) from exc

    claims = token.get("userinfo")

    if not claims:
        raise HTTPException(
            status_code=401,
            detail="Telegram user information is missing",
        )

    if claims.get("iss") != "https://oauth.telegram.org":
        raise HTTPException(
            status_code=401,
            detail="Invalid token issuer",
        )

    # Authlib has validated the OIDC state and nonce; discard temporary data.
    request.session.clear()

    try:
        user, raw_session_token = AuthService(db).login_with_telegram(claims)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid Telegram user information",
        ) from exc

    settings = get_settings()

    response = RedirectResponse(
        url=settings.frontend_url,
        status_code=303,
    )

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_session_token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )

    return response


@router.get("/me", response_model=UserSchema)
def get_me(
    current_user: UserORM = Depends(get_current_user),
) -> UserORM:
    return current_user

@router.patch("/me", response_model=UserSchema)
def update_me(
        payload: UserUpdateSchema,
        current_user: UserORM = Depends(get_current_user),
        db: Session = Depends(get_db),
) -> UserORM:
    return AuthService(db).update_display_name(
        user_id=current_user.id,
        display_name=payload.display_name,
    )


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)

    if raw_token:
        AuthService(db).revoke_session(raw_token)

    response = Response(status_code=204)

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=get_settings().session_cookie_secure,
        samesite="lax",
    )

    return response