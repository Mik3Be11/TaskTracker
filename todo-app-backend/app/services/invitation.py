from datetime import UTC, datetime, timedelta
import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_invitation_token
from app.repositories.invitation import InvitationRepository
from app.schemas.invitation import (
    InvitationCreateResponse,
    InvitationSchema,
)
from app.schemas.workspace import WorkspaceSchema


INVITATION_LIFETIME = timedelta(days=7)


class InvitationNotFound(Exception):
    """Приглашение не найдено или недействительно"""


class InvitationPermissionDenied(Exception):
    """Недостаточно прав для управления приглашениями"""


class InvitationAlreadyMember(Exception):
    """Пользователь уже состоит в рабочем пространстве"""


class InvitationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.invitation_repository = InvitationRepository(db)

    def create_invitation(
            self,
            workspace_id: str,
            user_id: str,
            inviter_role: str,
            invited_role: str,
    ) -> InvitationCreateResponse:
        workspace = self.invitation_repository.get_workspace(
            workspace_id=workspace_id,
            for_update=True,
        )
        if workspace is None or workspace.kind != "group":
            raise InvitationPermissionDenied(
                "Invitations are available only in group workspaces"
            )

        inviter_membership = self.invitation_repository.get_membership(
            workspace_id=workspace_id,
            user_id=user_id,
            for_update=True,
        )
        if inviter_membership is None or inviter_membership.role not in ("owner", "manager"):
            raise InvitationPermissionDenied(
                "You cannot invite members to this workspace"
            )

        if inviter_membership.role == "manager" and invited_role != "member":
            raise InvitationPermissionDenied(
                "Managers can invite members only"
            )

        token = secrets.token_urlsafe(32)
        token_hash = hash_invitation_token(token)
        expires_at = datetime.now(UTC) + INVITATION_LIFETIME

        try:
            invitation = self.invitation_repository.create_invitation(
                workspace_id=workspace_id,
                invited_by_id=user_id,
                token_hash=token_hash,
                role=invited_role,
                expires_at=expires_at,
            )

            self.db.commit()
            self.db.refresh(invitation)

            return InvitationCreateResponse(
                token=token,
                workspace_id=invitation.workspace_id,
                role=invitation.role,
                expires_at=invitation.expires_at,
            )
        except Exception:
            self.db.rollback()
            raise

    def list_active_invitations(
            self,
            workspace_id: str,
    ) -> list[InvitationSchema]:
        now = datetime.now(UTC)

        invitations = self.invitation_repository.get_active_invitations(
            workspace_id=workspace_id,
            now=now,
        )

        return [
            InvitationSchema(
                id=invitation.id,
                workspace_id=invitation.workspace_id,
                invited_by_id=invitation.invited_by_id,
                role=invitation.role,
                created_at=invitation.created_at,
                expires_at=invitation.expires_at,
            )
            for invitation in invitations
        ]

    def revoke_invitation(
            self,
            invitation_id: str,
            workspace_id: str,
            user_id: str,
            user_role: str,
    ) -> None:
        try:
            invitation = self.invitation_repository.get_by_id(
                invitation_id=invitation_id,
                workspace_id=workspace_id,
            )

            if (
                invitation is None
                or invitation.accepted_at is not None
                or invitation.revoked_at is not None
                or invitation.expires_at <= datetime.now(UTC)
            ):
                raise InvitationNotFound("Invitation not found")

            membership = self.invitation_repository.get_membership(
                workspace_id=workspace_id,
                user_id=user_id,
                for_update=True,
            )

            if membership is None or membership.role not in ("owner", "manager"):
                raise InvitationPermissionDenied(
                    "You cannot manage invitations in this workspace"
                )

            if membership.role == "manager" and invitation.invited_by_id != user_id:
                raise InvitationPermissionDenied(
                    "Managers can revoke only their own invitations"
                )

            invitation.revoked_at = datetime.now(UTC)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def accept_invitation(
            self,
            token: str,
            user_id: str,
    ) -> WorkspaceSchema:
        token_hash = hash_invitation_token(token)

        invitation = self.invitation_repository.get_by_token_hash(
            token_hash=token_hash
        )

        if (
            invitation is None
            or invitation.accepted_at is not None
            or invitation.revoked_at is not None
            or invitation.expires_at <= datetime.now(UTC)
        ):
            raise InvitationNotFound(
                "Invitation is invalid or expired"
            )

        existing_membership = self.invitation_repository.get_membership(
            workspace_id=invitation.workspace_id,
            user_id=user_id,
        )

        if existing_membership is not None:
            raise InvitationAlreadyMember(
                "You are already a member of this workspace"
            )

        workspace = self.invitation_repository.get_workspace(
            workspace_id=invitation.workspace_id
        )

        if workspace is None or workspace.kind != "group":
            raise InvitationNotFound("Workspace not found")

        now = datetime.now(UTC)

        self.invitation_repository.create_membership(
            workspace_id=invitation.workspace_id,
            user_id=user_id,
            role=invitation.role,
        )
        invitation.accepted_at = now

        try:
            self.db.commit()
            self.db.refresh(workspace)
        except IntegrityError as exc:
            self.db.rollback()
            raise InvitationAlreadyMember(
                "You are already a member of this workspace"
            ) from exc
        except Exception:
            self.db.rollback()
            raise

        return WorkspaceSchema(
            id=workspace.id,
            name=workspace.name,
            kind=workspace.kind,
            role=invitation.role,
            created_at=workspace.created_at,
        )
