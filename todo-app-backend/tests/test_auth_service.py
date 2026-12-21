from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models.base import Base
from app.models.user import UserORM
from app.models.user_session import UserSessionORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM
from app.services.auth import AuthService


def make_session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_first_telegram_login_creates_personal_workspace_and_session():
    engine, db = make_session()
    try:
        user, raw_token = AuthService(db).login_with_telegram(
            {
                "sub": "telegram-user-1",
                "name": "New User",
                "preferred_username": "new_user",
                "picture": "https://example.test/avatar.png",
            }
        )

        workspace = db.scalar(
            select(WorkspaceORM).where(
                WorkspaceORM.created_by_id == user.id,
                WorkspaceORM.kind == "personal",
            )
        )
        membership = db.scalar(
            select(WorkspaceMemberORM).where(
                WorkspaceMemberORM.workspace_id == workspace.id,
                WorkspaceMemberORM.user_id == user.id,
            )
        )
        session = db.scalar(
            select(UserSessionORM).where(
                UserSessionORM.user_id == user.id
            )
        )

        assert workspace is not None
        assert membership is not None
        assert membership.role == "owner"
        assert session is not None
        assert session.token_hash != raw_token
        assert user.display_name == "New User"
    finally:
        db.close()
        engine.dispose()


def test_existing_user_without_personal_workspace_is_repaired():
    engine, db = make_session()
    try:
        user = UserORM(
            telegram_sub="telegram-user-2",
            display_name="Chosen display name",
        )
        db.add(user)
        db.commit()

        logged_in_user, _ = AuthService(db).login_with_telegram(
            {
                "sub": "telegram-user-2",
                "name": "Telegram Profile Name",
                "preferred_username": "existing_user",
            }
        )

        workspace = db.scalar(
            select(WorkspaceORM).where(
                WorkspaceORM.created_by_id == user.id,
                WorkspaceORM.kind == "personal",
            )
        )
        membership = db.scalar(
            select(WorkspaceMemberORM).where(
                WorkspaceMemberORM.workspace_id == workspace.id,
                WorkspaceMemberORM.user_id == user.id,
            )
        )

        assert workspace is not None
        assert membership is not None
        assert membership.role == "owner"
        assert logged_in_user.display_name == "Chosen display name"
        assert logged_in_user.telegram_username == "existing_user"
    finally:
        db.close()
        engine.dispose()
