import logging

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.repositories.category import CategoryRepository
from app.schemas.category import (
    CategorySchema,
    CategoryUpdateSchema,
    CategoryCreateSchema,
)


logger = logging.getLogger(__name__)


class CategoryNotFound(Exception):
    """Категория не найдена"""


class CategoryService:
    def __init__(
            self,
            db: Session,
            cache: RedisCacheBackend,
            cache_key: str,
            task_cache_key: str,
    ) -> None:
        self.db = db
        self.category_repository = CategoryRepository(db)
        self.cache = cache
        self.cache_key = cache_key
        self.task_cache_key = task_cache_key

    def _get_cache_key(self, workspace_id: str) -> str:
        return f"{self.cache_key}:{workspace_id}"

    def list_categories(self, workspace_id: str) -> list[CategorySchema]:
        cache_key = self._get_cache_key(workspace_id)

        cached_categories = self.cache.get(cache_key)
        if isinstance(cached_categories, list):
            try:
                return [
                    CategorySchema.model_validate(category)
                    for category in cached_categories
                ]
            except ValidationError:
                logger.exception("Invalid category data in Redis cache")
                self.cache.delete(cache_key)
        elif cached_categories is not None:
            logger.error("Invalid category structure: expected list")
            self.cache.delete(cache_key)

        category_orm = self.category_repository.get_categories_all(
            workspace_id=workspace_id
        )
        category_read = [
            CategorySchema.model_validate(category)
            for category in category_orm
        ]

        categories_for_cache = [
            category.model_dump(mode="json")
            for category in category_read
        ]
        self.cache.set(cache_key, categories_for_cache)

        return category_read

    def create_category(
            self,
            category_create: CategoryCreateSchema,
            workspace_id: str,
    ) -> CategorySchema:
        try:
            category_orm = self.category_repository.create_category(
                name=category_create.name,
                workspace_id=workspace_id,
            )
            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
            return CategorySchema.model_validate(category_orm)
        except Exception:
            self.db.rollback()
            raise

    def update_category(
            self,
            category_id: str,
            category_update: CategoryUpdateSchema,
            workspace_id: str,
    ) -> CategorySchema:
        try:
            category_for_update = self.category_repository.get_category_by_id(
                category_id=category_id,
                workspace_id=workspace_id,
            )
            if category_for_update is None:
                raise CategoryNotFound(
                    f"Категория с id {category_id} не найдена"
                )

            if category_update.name is not None:
                category_for_update.name = category_update.name

            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
            return CategorySchema.model_validate(category_for_update)
        except Exception:
            self.db.rollback()
            raise

    def delete_category(
            self,
            category_id: str,
            workspace_id: str,
    ) -> None:
        try:
            category_for_delete = self.category_repository.get_category_by_id(
                category_id=category_id,
                workspace_id=workspace_id,
            )
            if category_for_delete is None:
                raise CategoryNotFound(
                    f"Категория с id {category_id} не найдена"
                )

            self.category_repository.delete_category(category_for_delete)
            self.db.commit()
            self.cache.delete(self._get_cache_key(workspace_id))
            self.cache.delete(f"{self.task_cache_key}:{workspace_id}")
        except Exception:
            self.db.rollback()
            raise
