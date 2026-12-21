import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from app.models.base import Base
from app.models.category import CategoryORM
from app.models.task import TaskORM
from app.models.user import UserORM
from app.models.user_session import UserSessionORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM
from app.models.workspace_invitation import WorkspaceInvitationORM


config = context.config


if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def get_database_url() -> str:
    # Neon exposes DATABASE_URL through PgBouncer for runtime queries and
    # DATABASE_URL_UNPOOLED for schema migrations. Allow an explicit override
    # for local/CI workflows, then fall back to the existing DATABASE_URL.
    database_url = (
        os.getenv("MIGRATIONS_DATABASE_URL")
        or os.getenv("DATABASE_URL_UNPOOLED")
        or os.getenv("DATABASE_URL")
    )

    if not database_url or not database_url.strip():
        raise RuntimeError(
            "DATABASE_URL or DATABASE_URL_UNPOOLED is required "
            "to run database migrations"
        )

    database_url = database_url.strip()

    if database_url.startswith("postgres://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
    elif database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]

    return database_url


target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        get_database_url(),
        poolclass=NullPool,
        connect_args={"connect_timeout": 10},
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
