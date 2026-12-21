"""add invitations and enforce workspace ownership"""

import os
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision = "4a2d9e7c1b60"
down_revision = "8865baff7ef8"
branch_labels = None
depends_on = None


def _backfill_legacy_data(connection) -> None:
    users = sa.table(
        "users",
        sa.column("id", sa.String()),
        sa.column("telegram_sub", sa.String()),
    )
    workspaces = sa.table(
        "workspaces",
        sa.column("id", sa.String()),
        sa.column("name", sa.String()),
        sa.column("kind", sa.String()),
        sa.column("created_by_id", sa.String()),
    )
    workspace_members = sa.table(
        "workspace_members",
        sa.column("id", sa.String()),
        sa.column("workspace_id", sa.String()),
        sa.column("user_id", sa.String()),
        sa.column("role", sa.String()),
    )
    tasks = sa.table(
        "tasks",
        sa.column("id", sa.String()),
        sa.column("workspace_id", sa.String()),
        sa.column("created_by_id", sa.String()),
    )
    categories = sa.table(
        "categories",
        sa.column("id", sa.String()),
        sa.column("workspace_id", sa.String()),
    )

    legacy_tasks_count = connection.execute(
        sa.select(sa.func.count())
        .select_from(tasks)
        .where(tasks.c.workspace_id.is_(None))
    ).scalar_one()

    legacy_categories_count = connection.execute(
        sa.select(sa.func.count())
        .select_from(categories)
        .where(categories.c.workspace_id.is_(None))
    ).scalar_one()

    unassigned_new_tasks_count = connection.execute(
        sa.select(sa.func.count())
        .select_from(tasks)
        .where(
            tasks.c.workspace_id.is_not(None),
            tasks.c.created_by_id.is_(None),
        )
    ).scalar_one()

    if unassigned_new_tasks_count:
        raise RuntimeError(
            "Some tasks already have a workspace but no creator. "
            "Resolve their created_by_id explicitly before migration."
        )

    if not legacy_tasks_count and not legacy_categories_count:
        return

    owner_telegram_sub = os.getenv("LEGACY_DATA_OWNER_TELEGRAM_SUB")

    if not owner_telegram_sub:
        raise RuntimeError(
            "Legacy tasks or categories without a workspace were found. "
            "Set LEGACY_DATA_OWNER_TELEGRAM_SUB to the Telegram subject "
            "of the account that should own this legacy data."
        )

    owner_id = connection.execute(
        sa.select(users.c.id).where(
            users.c.telegram_sub == owner_telegram_sub
        )
    ).scalar_one_or_none()

    if owner_id is None:
        raise RuntimeError(
            "The Telegram subject from LEGACY_DATA_OWNER_TELEGRAM_SUB "
            "does not match an existing user."
        )

    personal_workspace_id = connection.execute(
        sa.select(workspaces.c.id).where(
            workspaces.c.created_by_id == owner_id,
            workspaces.c.kind == "personal",
        )
    ).scalar_one_or_none()

    if personal_workspace_id is None:
        personal_workspace_id = str(uuid4())

        connection.execute(
            workspaces.insert().values(
                id=personal_workspace_id,
                name="Личное пространство",
                kind="personal",
                created_by_id=owner_id,
            )
        )

    existing_owner_id = connection.execute(
        sa.select(workspace_members.c.user_id).where(
            workspace_members.c.workspace_id == personal_workspace_id,
            workspace_members.c.role == "owner",
        )
    ).scalar_one_or_none()

    if existing_owner_id is not None and existing_owner_id != owner_id:
        raise RuntimeError(
            "The selected personal workspace already has another owner."
        )

    membership_id = connection.execute(
        sa.select(workspace_members.c.id).where(
            workspace_members.c.workspace_id == personal_workspace_id,
            workspace_members.c.user_id == owner_id,
        )
    ).scalar_one_or_none()

    if membership_id is None:
        connection.execute(
            workspace_members.insert().values(
                id=str(uuid4()),
                workspace_id=personal_workspace_id,
                user_id=owner_id,
                role="owner",
            )
        )
    else:
        connection.execute(
            workspace_members.update()
            .where(workspace_members.c.id == membership_id)
            .values(role="owner")
        )

    connection.execute(
        categories.update()
        .where(categories.c.workspace_id.is_(None))
        .values(workspace_id=personal_workspace_id)
    )

    connection.execute(
        tasks.update()
        .where(tasks.c.workspace_id.is_(None))
        .values(
            workspace_id=personal_workspace_id,
            created_by_id=owner_id,
        )
    )


def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("category_id", sa.String(), nullable=True),
    )

    op.create_foreign_key(
        "fk_tasks_category_id_categories",
        "tasks",
        "categories",
        ["category_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(
        "ix_tasks_category_id",
        "tasks",
        ["category_id"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_workspace_id",
        "tasks",
        ["workspace_id"],
        unique=False,
    )

    op.create_index(
        "ix_categories_workspace_id",
        "categories",
        ["workspace_id"],
        unique=False,
    )

    op.create_table(
        "workspace_invitations",
        sa.Column("workspace_id", sa.String(), nullable=False),
        sa.Column("invited_by_id", sa.String(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.String(), nullable=False),
        sa.CheckConstraint(
            "role IN ('manager', 'member')",
            name="ck_workspace_invitation_role",
        ),
        sa.ForeignKeyConstraint(
            ["invited_by_id"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "token_hash",
            name="uq_workspace_invitation_token_hash",
        ),
    )

    op.create_index(
        "ix_workspace_invitations_workspace_id",
        "workspace_invitations",
        ["workspace_id"],
        unique=False,
    )

    _backfill_legacy_data(op.get_bind())

    op.alter_column(
        "categories",
        "workspace_id",
        existing_type=sa.String(),
        nullable=False,
    )

    op.alter_column(
        "tasks",
        "workspace_id",
        existing_type=sa.String(),
        nullable=False,
    )

    op.alter_column(
        "tasks",
        "created_by_id",
        existing_type=sa.String(),
        nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "tasks",
        "created_by_id",
        existing_type=sa.String(),
        nullable=True,
    )

    op.alter_column(
        "tasks",
        "workspace_id",
        existing_type=sa.String(),
        nullable=True,
    )

    op.alter_column(
        "categories",
        "workspace_id",
        existing_type=sa.String(),
        nullable=True,
    )

    op.drop_index(
        "ix_workspace_invitations_workspace_id",
        table_name="workspace_invitations",
    )
    op.drop_table("workspace_invitations")

    op.drop_index("ix_categories_workspace_id", table_name="categories")
    op.drop_index("ix_tasks_workspace_id", table_name="tasks")
    op.drop_index("ix_tasks_category_id", table_name="tasks")

    op.drop_constraint(
        "fk_tasks_category_id_categories",
        "tasks",
        type_="foreignkey",
    )

    op.drop_column("tasks", "category_id")