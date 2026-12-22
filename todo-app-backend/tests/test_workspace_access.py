import os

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
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user, get_task_service, get_category_service
from app.db.session import get_db
from app.main import app
from app.models.base import Base
from app.models.user import UserORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM


class RecordingTaskService:
    def __init__(self):
        self.workspace_ids = []

    def list_tasks(self, **kwargs):
        self.workspace_ids.append(kwargs["workspace_id"])
        return []


class RecordingCategoryService:
    def __init__(self):
        self.workspace_ids = []

    def list_categories(self, *, workspace_id):
        self.workspace_ids.append(workspace_id)
        return []


@pytest.fixture
def scoped_api():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    db = Session(engine, expire_on_commit=False)

    user_a = UserORM(id="user-a", telegram_sub="telegram-a", display_name="User A")
    user_b = UserORM(id="user-b", telegram_sub="telegram-b", display_name="User B")
    user_c = UserORM(id="user-c", telegram_sub="telegram-c", display_name="User C")
    personal_a = WorkspaceORM(
        id="personal-a", name="Personal A", kind="personal", created_by_id="user-a"
    )
    group_a = WorkspaceORM(
        id="group-a", name="Group A", kind="group", created_by_id="user-b"
    )
    group_b = WorkspaceORM(
        id="group-b", name="Group B", kind="group", created_by_id="user-c"
    )
    db.add_all(
        [
            user_a,
            user_b,
            user_c,
            personal_a,
            group_a,
            group_b,
            WorkspaceMemberORM(
                id="membership-personal-a",
                workspace_id="personal-a",
                user_id="user-a",
                role="owner",
            ),
            WorkspaceMemberORM(
                id="membership-group-a",
                workspace_id="group-a",
                user_id="user-a",
                role="member",
            ),
            WorkspaceMemberORM(
                id="membership-group-b",
                workspace_id="group-b",
                user_id="user-c",
                role="owner",
            ),
        ]
    )
    db.commit()

    task_service = RecordingTaskService()
    category_service = RecordingCategoryService()
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user_a
    app.dependency_overrides[get_task_service] = lambda: task_service
    app.dependency_overrides[get_category_service] = lambda: category_service

    try:
        with TestClient(app) as client:
            yield client, task_service, category_service
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        db.close()
        engine.dispose()


def test_personal_workspace_is_default_for_task_and_category_lists(scoped_api):
    client, task_service, category_service = scoped_api

    tasks_response = client.get("/tasks")
    categories_response = client.get("/categories")

    assert tasks_response.status_code == 200
    assert categories_response.status_code == 200
    assert tasks_response.json() == []
    assert categories_response.json() == []
    assert task_service.workspace_ids == ["personal-a"]
    assert category_service.workspace_ids == ["personal-a"]


def test_member_can_select_a_group_workspace_they_belong_to(scoped_api):
    client, task_service, category_service = scoped_api
    headers = {"X-Workspace-ID": "group-a"}

    tasks_response = client.get("/tasks", headers=headers)
    categories_response = client.get("/categories", headers=headers)

    assert tasks_response.status_code == 200
    assert categories_response.status_code == 200
    assert task_service.workspace_ids == ["group-a"]
    assert category_service.workspace_ids == ["group-a"]


@pytest.mark.parametrize("workspace_id", ["group-b", "does-not-exist"])
@pytest.mark.parametrize("path", ["/tasks", "/categories"])
def test_routes_reject_workspace_ids_without_current_user_membership(
    scoped_api, workspace_id, path
):
    client, task_service, category_service = scoped_api

    response = client.get(path, headers={"X-Workspace-ID": workspace_id})

    assert response.status_code == 404
    assert response.json()["detail"] == "Workspace not found"
    assert task_service.workspace_ids == []
    assert category_service.workspace_ids == []
