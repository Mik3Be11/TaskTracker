from datetime import datetime
from sqlalchemy import String, Text, DateTime, func, UniqueConstraint
from sqlalchemy.orm import mapped_column, Mapped
from app.models.base import Base

class UserORM(Base):
    __tablename__ = "users"
    telegram_sub: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    telegram_username: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    avatar_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "telegram_sub",
            name="uq_users_telegram_sub",
        ),
    )