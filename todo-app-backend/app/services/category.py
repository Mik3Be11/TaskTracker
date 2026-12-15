from sqlalchemy.orm import Session
from app.repositories.category import CategoryRepository
from app.schemas.category import CategorySchema, CategoryUpdateSchema

class CategoryNotFound(Exception):
    """Категория не найдена"""

class CategoryService:
    def __init__(
            self,
            db: Session
    ) -> None:
        self.db = db
        self.category_repository = CategoryRepository(db)

    def list_categories(
            self
    ) -> list[CategorySchema]:
        category_orm = self.category_repository.get_categories_all()
        return [CategorySchema.model_validate(category) for category in category_orm]

    def create_category(
            self,
            category_create: CategorySchema
    ) -> CategorySchema:
        category_orm = self.category_repository.create_category(name=category_create.name)
        self.db.commit()
        return CategorySchema.model_validate(category_orm)

    def update_category(
            self,
            category_id: str, category_update: CategoryUpdateSchema
    ) -> CategorySchema:
        category_for_update = self.category_repository.get_category_by_id(category_id=category_id)
        if not category_for_update:
            raise CategoryNotFound(f"Категория с id {category_id} не найдена")
        if category_update.name is not None:
            category_for_update.name = category_update.name
        self.db.commit()
        return CategorySchema.model_validate(category_for_update)

    def delete_category(
            self,
            category_id: str
    ) -> None:
        category_for_delete = self.category_repository.get_category_by_id(category_id=category_id)
        if not category_for_delete:
            raise CategoryNotFound(f"Категория с id {category_id} не найдена")
        self.category_repository.delete_category(category_for_delete)
        self.db.commit()