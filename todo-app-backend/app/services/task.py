from datetime import date
import logging

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.repositories.task import TaskRepository
from app.schemas.task import (
    TaskCreateSchema,
    TaskUpdateSchema,
    TaskSchema,
    TaskSummarySchema,
)


logger = logging.getLogger(__name__)


class TaskNotFound(Exception):
    """Задача не найдена"""


class TaskPermissionDenied(Exception):
    """Недостаточно прав для выполнения операции"""


class TaskService:
    def __init__(
            self,
            db: Session,
            cache: RedisCacheBackend,
            cache_key: str,
    ) -> None:
        self.db = db
        self.task_repository = TaskRepository(db)
        self.cache = cache
        self.cache_key = cache_key

    def _get_cache_key(self, workspace_id: str) -> str:
        return f"{self.cache_key}:{workspace_id}"

    def get_summary(self, workspace_id: str) -> TaskSummarySchema:
        total, active, completed = self.task_repository.get_task_summary(
            workspace_id=workspace_id
        )
        return TaskSummarySchema(
            total=total,
            active=active,
            completed=completed,
        )

    def list_tasks(
            self,
            workspace_id: str,
            completed: bool | None = None,
            priority: str | None = None,
            assignee_id: str | None = None,
            category_id: str | None = None,
            due_before: date | None = None,
            due_after: date | None = None,
            search: str | None = None,
            limit: int = 50,
            offset: int = 0,
    ) -> list[TaskSchema]:
        use_cache = (
            completed is None
            and priority is None
            and assignee_id is None
            and category_id is None
            and due_before is None
            and due_after is None
            and not search
            and limit == 50
            and offset == 0
        )

        cache_key = self._get_cache_key(workspace_id)

        if use_cache:
            cached_tasks = self.cache.get(cache_key)

            if isinstance(cached_tasks, list):
                try:
                    return [
                        TaskSchema.model_validate(task)
                        for task in cached_tasks
                    ]
                except ValidationError:
                    logger.exception("Invalid task data in Redis cache")
                    self.cache.delete(cache_key)
            elif cached_tasks is not None:
                logger.error("Invalid task cache structure: expected list")
                self.cache.delete(cache_key)

        tasks_orm = self.task_repository.get_tasks_all(
            workspace_id=workspace_id,
            completed=completed,
            priority=priority,
            assignee_id=assignee_id,
            category_id=category_id,
            due_before=due_before,
            due_after=due_after,
            search=search,
            limit=limit,
            offset=offset,
        )

        task_read = [
            TaskSchema.model_validate(task)
            for task in tasks_orm
        ]

        if use_cache:
            tasks_for_cache = [
                task.model_dump(mode="json")
                for task in task_read
            ]
            self.cache.set(cache_key, tasks_for_cache)

        return task_read

    def _validate_assignee(
            self,
            workspace_id: str,
            assignee_id: str | None,
    ) -> None:
        if assignee_id is None:
            return

        if not self.task_repository.is_workspace_member(
            workspace_id=workspace_id,
            user_id=assignee_id,
        ):
            raise TaskPermissionDenied(
                "Assignee must be a member of this workspace"
            )

    def _validate_category(
            self,
            workspace_id: str,
            category_id: str | None,
    ) -> None:
        if category_id is None:
            return

        category = self.task_repository.get_category_by_id(
            category_id=category_id,
            workspace_id=workspace_id,
        )

        if category is None:
            raise TaskPermissionDenied(
                "Category does not belong to this workspace"
            )

    def create_task(
            self,
            task_create: TaskCreateSchema,
            workspace_id: str,
            created_by_id: str,
            role: str,
    ) -> TaskSchema:
        if role == "member":
            if (
                task_create.assignee_id is not None
                and task_create.assignee_id != created_by_id
            ):
                raise TaskPermissionDenied(
                    "Members can create tasks assigned only to themselves"
                )
            assignee_id = created_by_id
        else:
            assignee_id = task_create.assignee_id

        self._validate_assignee(workspace_id, assignee_id)
        self._validate_category(workspace_id, task_create.category_id)

        try:
            task_orm = self.task_repository.create_task(
                title=task_create.title,
                workspace_id=workspace_id,
                created_by_id=created_by_id,
                description=task_create.description,
                due_date=task_create.due_date,
                priority=task_create.priority,
                category_id=task_create.category_id,
                assignee_id=assignee_id,
            )
            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
            return TaskSchema.model_validate(task_orm)
        except Exception:
            self.db.rollback()
            raise

    def update_task(
            self,
            task_id: str,
            task_update: TaskUpdateSchema,
            workspace_id: str,
            user_id: str,
            role: str,
    ) -> TaskSchema:
        task_for_update = self.task_repository.get_task_by_id(
            task_id=task_id,
            workspace_id=workspace_id,
        )

        if task_for_update is None:
            raise TaskNotFound(f"Задача с id {task_id} не найдена")

        if role == "member":
            if task_for_update.assignee_id != user_id:
                raise TaskPermissionDenied(
                    "You can only update tasks assigned to you"
                )

            if task_update.model_fields_set != {"completed"}:
                raise TaskPermissionDenied(
                    "You can only change the task completion status"
                )

        fields = task_update.model_fields_set

        if "assignee_id" in fields:
            self._validate_assignee(workspace_id, task_update.assignee_id)

        if "category_id" in fields:
            self._validate_category(workspace_id, task_update.category_id)

        if "title" in fields:
            task_for_update.title = task_update.title
        if "completed" in fields:
            task_for_update.completed = task_update.completed
        if "description" in fields:
            task_for_update.description = task_update.description
        if "due_date" in fields:
            task_for_update.due_date = task_update.due_date
        if "priority" in fields:
            task_for_update.priority = task_update.priority
        if "category_id" in fields:
            task_for_update.category_id = task_update.category_id
        if "assignee_id" in fields:
            task_for_update.assignee_id = task_update.assignee_id

        try:
            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
            return TaskSchema.model_validate(task_for_update)
        except Exception:
            self.db.rollback()
            raise

    def delete_task(
            self,
            task_id: str,
            workspace_id: str,
            user_id: str,
            role: str,
    ) -> None:
        task_for_delete = self.task_repository.get_task_by_id(
            task_id=task_id,
            workspace_id=workspace_id,
        )

        if task_for_delete is None:
            raise TaskNotFound(f"Задача с id {task_id} не найдена")

        if role == "member" and task_for_delete.created_by_id != user_id:
            raise TaskPermissionDenied(
                "You can only delete tasks created by you"
            )

        try:
            self.task_repository.delete_task(task_for_delete)
            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
        except Exception:
            self.db.rollback()
            raise
