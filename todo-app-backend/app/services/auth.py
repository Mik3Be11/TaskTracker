from datetime import datetime, UTC

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import generate_session_token, hash_session_token, SESSION_LIFETIME
from app.models import user_session
from app.models.user import UserORM
from app.models.user_session import UserSessionORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM


class AuthService:
    def __init__(
            self,
            db: Session
    ) -> None:
        self.db = db

    def login_with_telegram(
            self,
            claims: dict,
    ) -> tuple[UserORM, str]:
        telegram_sub = claims.get("sub")
        if not isinstance(telegram_sub, str) or not telegram_sub:
            raise ValueError("Telegram subject is missing")
        username = claims.get("preferred_username")
        if not isinstance(username, str):
            username = None
        display_name = claims.get("name")
        if not isinstance(display_name, str) or not display_name.strip():
            display_name = username or "Пользователь Telegram"
        avatar_url = claims.get("picture")
        if not isinstance(avatar_url, str):
            avatar_url = None

        try:
            user = self.db.scalar(
                select(UserORM).where(
                    UserORM.telegram_sub == telegram_sub
                )
            )
            if user is None:
                user = UserORM(
                    telegram_sub=telegram_sub,
                    telegram_username=username,
                    display_name=display_name,
                    avatar_url=avatar_url,
                )
                self.db.add(user)
                self.db.flush()
                workspace = WorkspaceORM(
                    name="Личное пространство",
                    kind="personal",
                    created_by_id=user.id,
                )
                self.db.add(workspace)
                self.db.flush()

                membership = WorkspaceMemberORM(
                    workspace_id=workspace.id,
                    user_id=user.id,
                    role="owner",
                )
                self.db.add(membership)
            else:
                user.telegram_username = username
                user.avatar_url = avatar_url

            raw_token = generate_session_token()

            user_session = UserSessionORM(
                user_id=user.id,
                token_hash=hash_session_token(raw_token),
                expires_at=datetime.now(UTC) + SESSION_LIFETIME,
            )
            self.db.add(user_session)
            self.db.commit()
            self.db.refresh(user)
            return user, raw_token

        except Exception:
            self.db.rollback()
            raise

    def revoke_session(
            self,
            raw_token: str
    ) -> None:
        user_session = self.db.scalar(
            select(UserSessionORM).where(
                UserSessionORM.token_hash == hash_session_token(raw_token),
                UserSessionORM.revoked_at.is_(None),
            )
        )

        if user_session is None:
            return
        user_session.revoked_at = datetime.now(UTC)
        self.db.commit()

    def update_display_name(
            self,
            user_id: str,
            display_name: str,
    ) -> UserORM:
        try:
            user = self.db.get(UserORM, user_id)

            if user is None:
                raise ValueError("User not found")

            user.display_name = display_name

            self.db.commit()
            self.db.refresh(user)

            return user

        except Exception:
            self.db.rollback()
            raise