from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.services import invitation as invitation_module
from app.services.invitation import (
    InvitationAlreadyMember,
    InvitationNotFound,
    InvitationPermissionDenied,
    InvitationService,
)


class FakeSession:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def refresh(self, value):
        return None


class FakeInvitationRepository:
    def __init__(self, db):
        self.db = db
        self.workspace = SimpleNamespace(
            id="workspace-1",
            name="Design team",
            kind="group",
            created_at=datetime.now(UTC),
        )
        self.membership = SimpleNamespace(
            workspace_id="workspace-1",
            user_id="owner-1",
            role="owner",
        )
        self.invitation = None
        self.created_membership = None

    def get_membership(self, workspace_id, user_id, for_update=False):
        if (
            workspace_id == self.membership.workspace_id
            and user_id == self.membership.user_id
        ):
            return self.membership
        return None

    def create_invitation(self, **kwargs):
        self.invitation = SimpleNamespace(
            id="invitation-1",
            workspace_id=kwargs["workspace_id"],
            invited_by_id=kwargs["invited_by_id"],
            token_hash=kwargs["token_hash"],
            role=kwargs["role"],
            expires_at=kwargs["expires_at"],
            accepted_at=None,
            revoked_at=None,
            created_at=datetime.now(UTC),
        )
        return self.invitation

    def get_by_token_hash(self, token_hash):
        if self.invitation and token_hash == self.invitation.token_hash:
            return self.invitation
        return None

    def get_by_id(self, invitation_id, workspace_id):
        if (
            self.invitation
            and invitation_id == self.invitation.id
            and workspace_id == self.invitation.workspace_id
        ):
            return self.invitation
        return None

    def create_membership(self, workspace_id, user_id, role):
        self.created_membership = SimpleNamespace(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
        return self.created_membership

    def get_workspace(self, workspace_id, for_update=False):
        if workspace_id == self.workspace.id:
            return self.workspace
        return None


@pytest.fixture
def invitation_service(monkeypatch):
    monkeypatch.setattr(
        invitation_module,
        "InvitationRepository",
        FakeInvitationRepository,
    )
    db = FakeSession()
    service = InvitationService(db)
    return service, service.invitation_repository, db


def test_manager_can_invite_member_but_not_another_manager(invitation_service):
    service, repository, db = invitation_service
    repository.membership = SimpleNamespace(
        workspace_id="workspace-1",
        user_id="manager-1",
        role="manager",
    )

    with pytest.raises(InvitationPermissionDenied):
        service.create_invitation(
            workspace_id="workspace-1",
            user_id="manager-1",
            invited_role="manager",
        )

    assert repository.invitation is None
    assert db.commits == 0


def test_owner_can_create_single_use_member_invitation(invitation_service):
    service, repository, db = invitation_service
    repository.membership = SimpleNamespace(
        workspace_id="workspace-1",
        user_id="owner-1",
        role="owner",
    )

    result = service.create_invitation(
        workspace_id="workspace-1",
        user_id="owner-1",
        invited_role="member",
    )

    assert result.role == "member"
    assert result.token
    assert repository.invitation.token_hash != result.token
    assert db.commits == 1


def test_expired_invitation_cannot_be_accepted(invitation_service, monkeypatch):
    service, repository, db = invitation_service
    repository.invitation = SimpleNamespace(
        id="invitation-1",
        workspace_id="workspace-1",
        token_hash="expected-hash",
        role="member",
        expires_at=datetime.now(UTC) - timedelta(minutes=1),
        accepted_at=None,
        revoked_at=None,
    )

    monkeypatch.setattr(
        invitation_module,
        "hash_invitation_token",
        lambda token: "expected-hash",
    )

    with pytest.raises(InvitationNotFound):
        service.accept_invitation(
            token="raw-token",
            user_id="user-1",
        )


def test_invitation_acceptance_creates_membership_once(invitation_service, monkeypatch):
    service, repository, db = invitation_service
    invitation = SimpleNamespace(
        id="invitation-1",
        workspace_id="workspace-1",
        token_hash="expected-hash",
        role="manager",
        expires_at=datetime.now(UTC) + timedelta(days=1),
        accepted_at=None,
        revoked_at=None,
    )
    repository.invitation = invitation
    monkeypatch.setattr(invitation_module, "hash_invitation_token", lambda token: "expected-hash")

    result = service.accept_invitation(
        token="raw-token",
        user_id="user-2",
    )

    assert result.id == "workspace-1"
    assert result.role == "manager"
    assert invitation.accepted_at is not None
    assert repository.created_membership.user_id == "user-2"
    assert repository.created_membership.role == "manager"
    assert db.commits == 1


def test_already_accepted_invitation_cannot_be_reused(invitation_service, monkeypatch):
    service, repository, db = invitation_service
    repository.invitation = SimpleNamespace(
        id="invitation-1",
        workspace_id="workspace-1",
        token_hash="expected-hash",
        role="member",
        expires_at=datetime.now(UTC) + timedelta(days=1),
        accepted_at=datetime.now(UTC),
        revoked_at=None,
    )
    monkeypatch.setattr(invitation_module, "hash_invitation_token", lambda token: "expected-hash")

    with pytest.raises(InvitationNotFound):
        service.accept_invitation(
            token="raw-token",
            user_id="user-2",
        )

    assert repository.created_membership is None
    assert db.commits == 0


def test_manager_can_revoke_their_own_invitation(invitation_service):
    service, repository, db = invitation_service
    repository.membership = SimpleNamespace(
        workspace_id="workspace-1",
        user_id="manager-1",
        role="manager",
    )
    repository.invitation = SimpleNamespace(
        id="invitation-1",
        workspace_id="workspace-1",
        invited_by_id="manager-1",
        expires_at=datetime.now(UTC) + timedelta(days=1),
        accepted_at=None,
        revoked_at=None,
    )

    service.revoke_invitation(
        invitation_id="invitation-1",
        workspace_id="workspace-1",
        user_id="manager-1",
    )

    assert repository.invitation.revoked_at is not None
    assert db.commits == 1


def test_manager_cannot_revoke_another_managers_invitation(invitation_service):
    service, repository, db = invitation_service
    repository.membership = SimpleNamespace(
        workspace_id="workspace-1",
        user_id="manager-1",
        role="manager",
    )
    repository.invitation = SimpleNamespace(
        id="invitation-1",
        workspace_id="workspace-1",
        invited_by_id="manager-2",
        expires_at=datetime.now(UTC) + timedelta(days=1),
        accepted_at=None,
        revoked_at=None,
    )

    with pytest.raises(InvitationPermissionDenied):
        service.revoke_invitation(
            invitation_id="invitation-1",
            workspace_id="workspace-1",
            user_id="manager-1",
        )

    assert repository.invitation.revoked_at is None
    assert db.commits == 0
    assert db.rollbacks == 1
