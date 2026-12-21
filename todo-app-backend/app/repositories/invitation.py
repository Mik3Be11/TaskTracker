from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace import WorkspaceORM
from app.models.workspace_invitation import WorkspaceInvitationORM
from app.models.workspace_member import WorkspaceMemberORM


class InvitationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_invitation(
            self,
            workspace_id: str,
            invited_by_id: str,
            token_hash: str,
            role: str,
            expires_at: datetime,
    ) -> WorkspaceInvitationORM:
        invitation = WorkspaceInvitationORM(
            workspace_id=workspace_id,
            invited_by_id=invited_by_id,
            token_hash=token_hash,
            role=role,
            expires_at=expires_at,
        )
        self.db.add(invitation)
        return invitation

    def get_by_token_hash(
            self,
            token_hash: str,
    ) -> WorkspaceInvitationORM | None:
        statement = (
            select(WorkspaceInvitationORM)
            .where(WorkspaceInvitationORM.token_hash == token_hash)
            .with_for_update()
        )
        return self.db.scalar(statement)

    def get_by_id(
            self,
            invitation_id: str,
            workspace_id: str,
    ) -> WorkspaceInvitationORM | None:
        statement = (
            select(WorkspaceInvitationORM)
            .where(
                WorkspaceInvitationORM.id == invitation_id,
                WorkspaceInvitationORM.workspace_id == workspace_id,
            )
            .with_for_update()
        )
        return self.db.scalar(statement)

    def get_active_invitations(
            self,
            workspace_id: str,
            now: datetime,
    ) -> list[WorkspaceInvitationORM]:
        statement = (
            select(WorkspaceInvitationORM)
            .where(
                WorkspaceInvitationORM.workspace_id == workspace_id,
                WorkspaceInvitationORM.accepted_at.is_(None),
                WorkspaceInvitationORM.revoked_at.is_(None),
                WorkspaceInvitationORM.expires_at > now,
            )
            .order_by(WorkspaceInvitationORM.created_at.desc())
        )
        return self.db.scalars(statement).all()

    def get_membership(
            self,
            workspace_id: str,
            user_id: str,
            for_update: bool = False,
    ) -> WorkspaceMemberORM | None:
        statement = select(WorkspaceMemberORM).where(
            WorkspaceMemberORM.workspace_id == workspace_id,
            WorkspaceMemberORM.user_id == user_id,
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    def create_membership(
            self,
            workspace_id: str,
            user_id: str,
            role: str,
    ) -> WorkspaceMemberORM:
        membership = WorkspaceMemberORM(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
        self.db.add(membership)
        return membership

    def get_workspace(
            self,
            workspace_id: str,
            for_update: bool = False,
    ) -> WorkspaceORM | None:
        statement = select(WorkspaceORM).where(
            WorkspaceORM.id == workspace_id
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)