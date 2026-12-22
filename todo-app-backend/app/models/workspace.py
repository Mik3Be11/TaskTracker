from datetime import datetime
from sqlalchemy import String, ForeignKey, DateTime, func, CheckConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class WorkspaceORM(Base):
    __tablename__ = "workspaces"
    name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    created_by_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "kind IN ('personal', 'group')",
            name="ck_workspace_kind",
        ),
        Index(
            "uq_workspace_personal_creator",
            "created_by_id",
            unique=True,
            postgresql_where=text("kind = 'personal'"),
        )
    )