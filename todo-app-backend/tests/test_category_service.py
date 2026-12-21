from types import SimpleNamespace

import pytest

from app.schemas.category import CategoryCreateSchema, CategoryUpdateSchema
from app.services import category as category_module
from app.services.category import CategoryNotFound, CategoryService


class FakeSession:
    def __init__(self, fail_commit=False):
        self.commits = 0
        self.rollbacks = 0
        self.fail_commit = fail_commit

    def commit(self):
        self.commits += 1
        if self.fail_commit:
            raise RuntimeError("database commit failed")

    def rollback(self):
        self.rollbacks += 1


class FakeCache:
    def __init__(self):
        self.deleted = []

    def get(self, key):
        return None

    def set(self, key, value):
        return None

    def delete(self, key):
        self.deleted.append(key)


class FakeCategoryRepository:
    def __init__(self, db):
        self.db = db
        self.category = SimpleNamespace(
            id="category-1",
            name="Work",
            workspace_id="workspace-1",
        )
        self.deleted = None

    def create_category(self, name, workspace_id):
        self.category = SimpleNamespace(
            id="category-1",
            name=name,
            workspace_id=workspace_id,
        )
        return self.category

    def get_category_by_id(self, category_id, workspace_id):
        if category_id == self.category.id and workspace_id == self.category.workspace_id:
            return self.category
        return None

    def delete_category(self, category):
        self.deleted = category


@pytest.fixture
def category_service(monkeypatch):
    monkeypatch.setattr(
        category_module,
        "CategoryRepository",
        FakeCategoryRepository,
    )
    db = FakeSession()
    cache = FakeCache()
    service = CategoryService(
        db=db,
        cache=cache,
        cache_key="categories",
        task_cache_key="tasks",
    )
    return service, service.category_repository, db, cache


def test_create_category_commits_and_invalidates_cache(category_service):
    service, repository, db, cache = category_service

    result = service.create_category(
        CategoryCreateSchema(name="Personal"),
        workspace_id="workspace-1",
    )

    assert result.id == "category-1"
    assert result.name == "Personal"
    assert db.commits == 1
    assert db.rollbacks == 0
    assert cache.deleted == ["categories:workspace-1"]


def test_update_category_changes_name(category_service):
    service, repository, db, cache = category_service

    result = service.update_category(
        category_id="category-1",
        category_update=CategoryUpdateSchema(name="Operations"),
        workspace_id="workspace-1",
    )

    assert result.name == "Operations"
    assert db.commits == 1
    assert cache.deleted == ["categories:workspace-1"]


def test_delete_category_invalidates_category_and_task_caches(category_service):
    service, repository, db, cache = category_service

    service.delete_category(
        category_id="category-1",
        workspace_id="workspace-1",
    )

    assert repository.deleted is repository.category
    assert db.commits == 1
    assert cache.deleted == [
        "categories:workspace-1",
        "tasks:workspace-1",
    ]


def test_failed_category_commit_rolls_back_and_keeps_cache(category_service):
    service, repository, db, cache = category_service
    db.fail_commit = True

    with pytest.raises(RuntimeError, match="database commit failed"):
        service.create_category(
            CategoryCreateSchema(name="Personal"),
            workspace_id="workspace-1",
        )

    assert db.commits == 1
    assert db.rollbacks == 1
    assert cache.deleted == []


def test_update_missing_category_raises_not_found_and_rolls_back(category_service):
    service, repository, db, cache = category_service

    with pytest.raises(CategoryNotFound):
        service.update_category(
            category_id="missing",
            category_update=CategoryUpdateSchema(name="Other"),
            workspace_id="workspace-1",
        )

    assert db.commits == 0
    assert db.rollbacks == 1
