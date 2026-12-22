import os
from datetime import UTC, datetime, timedelta

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tasktracker")
os.environ.setdefault("TELEGRAM_CLIENT_ID", "ci-telegram-client")
os.environ.setdefault("TELEGRAM_CLIENT_SECRET", "ci-telegram-secret")
os.environ.setdefault("TELEGRAM_REDIRECT_URI", "http://localhost:8080/auth/telegram/callback")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("OIDC_SESSION_SECRET", "ci-only-signing-secret-" + "x" * 40)
os.environ.setdefault("SESSION_COOKIE_SECURE", "false")
os.environ.setdefault("API_ROOT_PATH", "")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_cache_backend, get_current_user
from app.db.session import get_db
from app.main import app
from app.models.base import Base
from app.models.category import CategoryORM
from app.models.task import TaskORM
from app.models.user import UserORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_invitation import WorkspaceInvitationORM
from app.models.workspace_member import WorkspaceMemberORM


class MemoryCache:
    def __init__(self):
        self.values = {}

    def get(self, key):
        return self.values.get(key)

    def set(self, key, value):
        self.values[key] = value

    def delete(self, key):
        self.values.pop(key, None)


@pytest.fixture
def workspace_api():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    # PostgreSQL applies this partial unique index only to owner rows.
    # SQLAlchemy's PostgreSQL-only predicate is ignored by SQLite, so remove
    # the over-restrictive SQLite index for multi-member authorization tests.
    with engine.begin() as connection:
        connection.execute(text("DROP INDEX IF EXISTS uq_workspace_single_owner"))
    db = Session(engine, expire_on_commit=False)

    owner = UserORM(
        id="owner-a",
        telegram_sub="telegram-owner-a",
        display_name="Owner A",
    )
    manager = UserORM(
        id="manager-a",
        telegram_sub="telegram-manager-a",
        display_name="Manager A",
    )
    member = UserORM(
        id="member-a",
        telegram_sub="telegram-member-a",
        display_name="Member A",
    )
    outsider = UserORM(
        id="outsider-b",
        telegram_sub="telegram-outsider-b",
        display_name="Outsider B",
    )

    workspace_a = WorkspaceORM(
        id="workspace-a",
        name="Workspace A",
        kind="group",
        created_by_id=owner.id,
    )
    workspace_b = WorkspaceORM(
        id="workspace-b",
        name="Workspace B",
        kind="group",
        created_by_id=outsider.id,
    )

    local_category = CategoryORM(
        id="category-a",
        name="Local category",
        workspace_id=workspace_a.id,
    )
    foreign_category = CategoryORM(
        id="category-b",
        name="Foreign category",
        workspace_id=workspace_b.id,
    )
    local_task = TaskORM(
        id="task-a",
        title="Local task",
        workspace_id=workspace_a.id,
        created_by_id=owner.id,
        assignee_id=owner.id,
        category_id=local_category.id,
    )
    foreign_task = TaskORM(
        id="task-b",
        title="Foreign task",
        workspace_id=workspace_b.id,
        created_by_id=outsider.id,
        assignee_id=outsider.id,
        category_id=foreign_category.id,
    )
    foreign_invitation = WorkspaceInvitationORM(
        id="invitation-b",
        workspace_id=workspace_b.id,
        invited_by_id=outsider.id,
        token_hash="b" * 64,
        role="member",
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )

    db.add_all(
        [
            owner,
            manager,
            member,
            outsider,
            workspace_a,
            workspace_b,
            WorkspaceMemberORM(
                id="membership-owner-a",
                workspace_id=workspace_a.id,
                user_id=owner.id,
                role="owner",
            ),
            WorkspaceMemberORM(
                id="membership-manager-a",
                workspace_id=workspace_a.id,
                user_id=manager.id,
                role="manager",
            ),
            WorkspaceMemberORM(
                id="membership-member-a",
                workspace_id=workspace_a.id,
                user_id=member.id,
                role="member",
            ),
            WorkspaceMemberORM(
                id="membership-outsider-b",
                workspace_id=workspace_b.id,
                user_id=outsider.id,
                role="owner",
            ),
            local_category,
            foreign_category,
            local_task,
            foreign_task,
            foreign_invitation,
        ]
    )
    db.commit()

    actor = {"user": owner, "users": {"owner": owner, "manager": manager, "member": member}}
    cache = MemoryCache()
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: actor["user"]
    app.dependency_overrides[get_cache_backend] = lambda: cache

    try:
        with TestClient(app) as client:
            yield client, db, actor
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        db.close()
        engine.dispose()


def _workspace_headers(workspace_id="workspace-a"):
    return {
        "X-Workspace-ID": workspace_id,
        "X-Requested-With": "XMLHttpRequest",
    }


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("patch", "/tasks/task-b", {"title": "Tampered task"}),
        ("delete", "/tasks/task-b", None),
    ],
)
def test_task_routes_cannot_mutate_task_from_another_workspace(
    workspace_api,
    method,
    path,
    payload,
):
    client, db, _ = workspace_api

    response = getattr(client, method)(
        path,
        headers=_workspace_headers(),
        json=payload,
    ) if payload is not None else getattr(client, method)(
        path,
        headers=_workspace_headers(),
    )

    assert response.status_code == 404
    assert db.get(TaskORM, "task-b").title == "Foreign task"


@pytest.mark.parametrize(
    ("method", "payload"),
    [
        ("patch", {"name": "Tampered category"}),
        ("delete", None),
    ],
)
def test_category_routes_cannot_mutate_category_from_another_workspace(
    workspace_api,
    method,
    payload,
):
    client, db, _ = workspace_api

    response = getattr(client, method)(
        "/categories/category-b",
        headers=_workspace_headers(),
        json=payload,
    ) if payload is not None else getattr(client, method)(
        "/categories/category-b",
        headers=_workspace_headers(),
    )

    assert response.status_code == 404
    assert db.get(CategoryORM, "category-b").name == "Foreign category"


def test_task_creation_rejects_category_from_another_workspace(workspace_api):
    client, db, _ = workspace_api

    response = client.post(
        "/tasks",
        headers=_workspace_headers(),
        json={
            "title": "Task with foreign category",
            "category_id": "category-b",
        },
    )

    assert response.status_code == 403
    assert db.query(TaskORM).filter(TaskORM.title == "Task with foreign category").count() == 0


def test_workspace_members_and_invitations_are_not_visible_to_non_members(
    workspace_api,
):
    client, _, _ = workspace_api

    members_response = client.get(
        "/workspaces/members",
        headers=_workspace_headers("workspace-b"),
    )
    invitations_response = client.get(
        "/invitations",
        headers=_workspace_headers("workspace-b"),
    )

    assert members_response.status_code == 404
    assert invitations_response.status_code == 404


def test_invitation_from_another_workspace_cannot_be_revoked_by_id(
    workspace_api,
):
    client, db, _ = workspace_api

    response = client.delete(
        "/invitations/invitation-b",
        headers=_workspace_headers("workspace-a"),
    )

    assert response.status_code == 404
    assert db.get(WorkspaceInvitationORM, "invitation-b").revoked_at is None


def test_workspace_owner_cannot_manage_members_in_another_workspace(
    workspace_api,
):
    client, db, _ = workspace_api

    response = client.patch(
        "/workspaces/members/outsider-b",
        headers=_workspace_headers("workspace-a"),
        json={"role": "manager"},
    )

    assert response.status_code == 404
    assert db.get(WorkspaceMemberORM, "membership-outsider-b").role == "owner"


def test_member_cannot_create_categories_or_manage_workspace_roles(
    workspace_api,
):
    client, _, actor = workspace_api
    actor["user"] = actor["users"]["member"]

    category_response = client.post(
        "/categories",
        headers=_workspace_headers(),
        json={"name": "Member category"},
    )
    role_response = client.patch(
        "/workspaces/members/manager-a",
        headers=_workspace_headers(),
        json={"role": "member"},
    )
    invitation_response = client.post(
        "/invitations",
        headers=_workspace_headers(),
        json={"role": "member"},
    )

    assert category_response.status_code == 403
    assert role_response.status_code == 403
    assert invitation_response.status_code == 403


def test_manager_cannot_issue_manager_invitation(workspace_api):
    client, _, actor = workspace_api
    actor["user"] = actor["users"]["manager"]

    response = client.post(
        "/invitations",
        headers=_workspace_headers(),
        json={"role": "manager"},
    )

    assert response.status_code == 403


def test_manager_can_issue_member_invitation(workspace_api):
    client, _, actor = workspace_api
    actor["user"] = actor["users"]["manager"]

    response = client.post(
        "/invitations",
        headers=_workspace_headers(),
        json={"role": "member"},
    )

    assert response.status_code == 201
    assert response.json()["workspace_id"] == "workspace-a"
    assert response.json()["role"] == "member"
