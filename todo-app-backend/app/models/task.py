from datetime import date
from sqlalchemy import ForeignKey, Text, Date, String, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class TaskORM(Base):
    __tablename__ = "tasks"
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey(
            "workspaces.id",
            ondelete="CASCADE",
            name="fk_tasks_workspace_id_workspaces",
        ),
        nullable=False,
        index=True,
    )
    created_by_id: Mapped[str] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="RESTRICT",
            name="fk_tasks_created_by_id_users",
        ),
        nullable=False,
    )
    assignee_id: Mapped[str | None] = mapped_column(
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
            name="fk_tasks_assignee_id_users",
        ),
        nullable=True,
    )
    category_id: Mapped[str | None] = mapped_column(
        ForeignKey(
            "categories.id",
            ondelete="SET NULL",
            name="fk_tasks_category_id_categories",
        ),
        nullable=True,
        index=True,
    )
    title: Mapped[str]
    completed: Mapped[bool] = mapped_column(
        default=False
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    due_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    priority: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        server_default="medium",
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
          "priority IN ('low', 'medium', 'high')",
            name="ck_tasks_priority",
        ),
    )