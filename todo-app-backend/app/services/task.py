from sqlalchemy.orm import Session
from app.cache.redis_cache import RedisCacheBackend
from app.repositories.task import TaskRepository
from app.schemas.task import TaskCreateSchema, TaskUpdateSchema, TaskSchema
import logging
from pydantic import ValidationError

logger = logging.getLogger(__name__)

class TaskNotFound(Exception):
    """Задача не найдена"""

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

    def list_tasks(
            self
    ) -> list[TaskSchema]:
        cached_tasks = self.cache.get(self.cache_key)
        if isinstance(cached_tasks, list):
            try:
                return [
                    TaskSchema.model_validate(task) for task in cached_tasks
                ]
            except ValidationError:
                logger.exception("Invalid task data in Redis cache")
                self.cache.delete(self.cache_key)
        elif cached_tasks is not None:
            logger.error("Invalid task cache structure: expected list")
            self.cache.delete(self.cache_key)
        tasks_orm = self.task_repository.get_tasks_all()
        task_read = [TaskSchema.model_validate(task) for task in tasks_orm]
        tasks_for_cache = [task.model_dump(mode="json") for task in task_read]
        self.cache.set(self.cache_key, tasks_for_cache)
        return task_read

    def create_task(
            self,
            task_create: TaskCreateSchema
    ) -> TaskSchema:
        task_orm = self.task_repository.create_task(title=task_create.title)
        self.db.commit()
        self.cache.delete(self.cache_key)
        return TaskSchema.model_validate(task_orm)

    def update_task(
            self,
            task_id: str,
            task_update: TaskUpdateSchema
    ) -> TaskSchema:
        task_for_update = self.task_repository.get_task_by_id(task_id=task_id)
        if not task_for_update:
            raise TaskNotFound(f"Задача с id {task_id} не найдена")
        if task_update.title is not None:
            task_for_update.title = task_update.title
        if task_update.completed is not None:
            task_for_update.completed = task_update.completed
        self.db.commit()
        self.cache.delete(self.cache_key)
        return TaskSchema.model_validate(task_for_update)

    def delete_task(
            self,
            task_id: str
    ) -> None:
        task_for_delete = self.task_repository.get_task_by_id(task_id=task_id)
        if not task_for_delete:
            raise TaskNotFound(f"Задача с id {task_id} не найдена")
        self.task_repository.delete_task(task_for_delete)
        self.db.commit()
        self.cache.delete(self.cache_key)