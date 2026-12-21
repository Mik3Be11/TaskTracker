from types import SimpleNamespace

import pytest

from app.schemas.task import TaskCreateSchema, TaskUpdateSchema
from app.services import task as task_module
from app.services.task import TaskPermissionDenied, TaskService


class FakeSession:
    def __init__(self):
        self.commits = 0
        self.rollbacks = 0

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class FakeCache:
    def __init__(self):
        self.deleted = []

    def get(self, key):
        return None

    def set(self, key, value):
        pass

    def delete(self, key):
        self.deleted.append(key)


class FakeTaskRepository:
    def __init__(self, db):
        self.db = db
        self.task = None
        self.created = None
        self.allowed_members = {"user-1", "user-2"}

    def get_task_by_id(self, task_id, workspace_id):
        if (
            self.task is not None
            and self.task.id == task_id
            and self.task.workspace_id == workspace_id
        ):
            return self.task
        return None

    def is_workspace_member(self, workspace_id, user_id):
        return user_id in self.allowed_members

    def get_category_by_id(self, category_id, workspace_id):
        if category_id == "category-1" and workspace_id == "workspace-1":
            return SimpleNamespace(id=category_id)
        return None

    def create_task(self, **kwargs):
        self.created = kwargs
        return SimpleNamespace(
            id="task-new",
            title=kwargs["title"],
            completed=False,
            description=kwargs["description"],
            due_date=kwargs["due_date"],
            priority=kwargs["priority"],
            workspace_id=kwargs["workspace_id"],
            created_by_id=kwargs["created_by_id"],
            assignee_id=kwargs["assignee_id"],
            category_id=kwargs["category_id"],
        )

    def delete_task(self, task):
        pass


@pytest.fixture
def task_service(monkeypatch):
    monkeypatch.setattr(task_module, "TaskRepository", FakeTaskRepository)
    db = FakeSession()
    cache = FakeCache()
    service = TaskService(
        db=db,
        cache=cache,
        cache_key="tasks",
    )
    return service, service.task_repository, db, cache


def make_task(assignee_id="user-1", created_by_id="user-1"):
    return SimpleNamespace(
        id="task-1",
        title="Prepare report",
        completed=False,
        description=None,
        due_date=None,
        priority="medium",
        workspace_id="workspace-1",
        created_by_id=created_by_id,
        assignee_id=assignee_id,
        category_id=None,
    )


def test_member_can_complete_task_assigned_to_them(task_service):
    service, repository, db, cache = task_service
    repository.task = make_task()

    result = service.update_task(
        task_id="task-1",
        task_update=TaskUpdateSchema(completed=True),
        workspace_id="workspace-1",
        user_id="user-1",
        role="member",
    )

    assert result.completed is True
    assert db.commits == 1
    assert cache.deleted == ["tasks:workspace-1"]


def test_member_cannot_edit_task_title(task_service):
    service, repository, db, cache = task_service
    repository.task = make_task()

    with pytest.raises(TaskPermissionDenied):
        service.update_task(
            task_id="task-1",
            task_update=TaskUpdateSchema(title="Changed title"),
            workspace_id="workspace-1",
            user_id="user-1",
            role="member",
        )

    assert repository.task.title == "Prepare report"
    assert db.commits == 0
    assert cache.deleted == []


def test_member_cannot_change_task_assigned_to_another_user(task_service):
    service, repository, db, cache = task_service
    repository.task = make_task(assignee_id="user-2")

    with pytest.raises(TaskPermissionDenied):
        service.update_task(
            task_id="task-1",
            task_update=TaskUpdateSchema(completed=True),
            workspace_id="workspace-1",
            user_id="user-1",
            role="member",
        )

    assert repository.task.completed is False
    assert db.commits == 0


def test_member_created_task_is_assigned_to_them(task_service):
    service, repository, db, cache = task_service

    result = service.create_task(
        task_create=TaskCreateSchema(title="My task"),
        workspace_id="workspace-1",
        created_by_id="user-1",
        role="member",
    )

    assert repository.created["created_by_id"] == "user-1"
    assert repository.created["assignee_id"] == "user-1"
    assert result.assignee_id == "user-1"
    assert db.commits == 1


def test_member_cannot_create_task_for_another_assignee(task_service):
    service, repository, db, cache = task_service

    with pytest.raises(TaskPermissionDenied):
        service.create_task(
            task_create=TaskCreateSchema(
                title="Task for teammate",
                assignee_id="user-2",
            ),
            workspace_id="workspace-1",
            created_by_id="user-1",
            role="member",
        )

    assert repository.created is None
    assert db.commits == 0


def test_task_category_must_belong_to_current_workspace(task_service):
    service, repository, db, cache = task_service
    repository.allowed_members.add("user-1")

    with pytest.raises(TaskPermissionDenied):
        service.create_task(
            task_create=TaskCreateSchema(
                title="Task with foreign category",
                category_id="category-foreign",
            ),
            workspace_id="workspace-1",
            created_by_id="user-1",
            role="owner",
        )

    assert repository.created is None
    assert db.commits == 0
