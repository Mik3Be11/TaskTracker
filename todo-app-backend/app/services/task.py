from sqlalchemy.orm import Session
from app.cache.redis_cache import RedisCacheBackend
from app.repositories.task import TaskRepository
from app.schemas.task import TaskCreateSchema, TaskUpdateSchema, TaskSchema

class TaskNotFound(Exception):
    """Задача не найдена"""

class TaskService:
    def __init__(
            self,
            db: Session,
            cache_redis_url: str,
            cache_ttl_seconds: int,
            cache_tasks_key: str
    ) -> None:
        self.db = db
        self.task_repository = TaskRepository(db)
        self.cache = RedisCacheBackend(
            cache_redis_url,
            cache_ttl_seconds
        )
        self.cache_tasks_key = cache_tasks_key

    def list_tasks(
            self
    ) -> list[TaskSchema]:
        cached_tasks = self.cache.get(self.cache_tasks_key)
        if cached_tasks is not None:
            return [TaskSchema.model_validate(task) for task in cached_tasks]
        tasks_orm = self.task_repository.get_tasks_all()
        task_read = [TaskSchema.model_validate(task) for task in tasks_orm]
        tasks_for_cache = [task.model_dump(mode="json") for task in task_read]
        self.cache.set(self.cache_tasks_key, tasks_for_cache)
        return task_read

    def create_task(
            self,
            task_create: TaskCreateSchema
    ) -> TaskSchema:
        task_orm = self.task_repository.create_task(title=task_create.title)
        self.db.commit()
        self.cache.delete(self.cache_tasks_key)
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
        self.cache.delete(self.cache_tasks_key)
        return TaskSchema.model_validate(task_for_update)

    def delete_task(
            self,
            task_id: str
    ) -> None:
        self.cache.delete(self.cache_tasks_key)
        task_for_delete = self.task_repository.get_task_by_id(task_id=task_id)
        if not task_for_delete:
            raise TaskNotFound(f"Задача с id {task_id} не найдена")
        self.task_repository.delete_task(task_for_delete)
        self.db.commit()
        self.cache.delete(self.cache_tasks_key)