from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import CategoryORM


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_categories_all(self, workspace_id: str) -> list[CategoryORM]:
        statement = select(CategoryORM).where(
            CategoryORM.workspace_id == workspace_id
        )
        return self.db.scalars(statement).all()

    def get_category_by_id(
            self,
            category_id: str,
            workspace_id: str,
    ) -> CategoryORM | None:
        statement = select(CategoryORM).where(
            CategoryORM.id == category_id,
            CategoryORM.workspace_id == workspace_id,
        )
        return self.db.scalar(statement)

    def create_category(
            self,
            name: str,
            workspace_id: str,
    ) -> CategoryORM:
        new_category = CategoryORM(
            name=name,
            workspace_id=workspace_id,
        )
        self.db.add(new_category)
        return new_category

    def delete_category(self, category: CategoryORM) -> None:
        self.db.delete(category)