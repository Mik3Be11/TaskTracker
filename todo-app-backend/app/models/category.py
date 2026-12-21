from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class CategoryORM(Base):
    __tablename__ = "categories"
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey(
            "workspaces.id",
            ondelete="CASCADE",
            name="fk_categories_workspace_id_workspaces",
        ),
        nullable=False,
        index=True,
    )
    name: Mapped[str]