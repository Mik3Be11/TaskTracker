from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.task import TaskORM
from app.models.user import UserORM
from app.models.workspace import WorkspaceORM
from app.models.workspace_member import WorkspaceMemberORM


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_workspaces(
            self,
            user_id: str,
    ) -> list[tuple[WorkspaceORM, str]]:
        statement = (
            select(WorkspaceORM, WorkspaceMemberORM.role)
            .join(
                WorkspaceMemberORM,
                WorkspaceMemberORM.workspace_id == WorkspaceORM.id,
            )
            .where(WorkspaceMemberORM.user_id == user_id)
            .order_by(WorkspaceORM.created_at)
        )

        rows = self.db.execute(statement).all()

        return [
            (workspace, role)
            for workspace, role in rows
        ]

    def create_group_workspace(
            self,
            name: str,
            user_id: str,
    ) -> WorkspaceORM:
        workspace = WorkspaceORM(
            name=name,
            kind="group",
            created_by_id=user_id,
        )
        self.db.add(workspace)
        self.db.flush()

        membership = WorkspaceMemberORM(
            workspace_id=workspace.id,
            user_id=user_id,
            role="owner",
        )
        self.db.add(membership)

        return workspace

    def get_workspace(
            self,
            workspace_id: str,
            for_update: bool = False,
    ) -> WorkspaceORM | None:
        statement = select(WorkspaceORM).where(
            WorkspaceORM.id == workspace_id
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    def get_workspace_members(
            self,
            workspace_id: str,
    ) -> list[tuple[WorkspaceMemberORM, UserORM]]:
        statement = (
            select(WorkspaceMemberORM, UserORM)
            .join(
                UserORM,
                UserORM.id == WorkspaceMemberORM.user_id,
            )
            .where(
                WorkspaceMemberORM.workspace_id == workspace_id,
            )
            .order_by(WorkspaceMemberORM.joined_at)
        )

        return self.db.execute(statement).all()

    def get_member(
            self,
            workspace_id: str,
            user_id: str,
            for_update: bool = False,
    ) -> WorkspaceMemberORM | None:
        statement = select(WorkspaceMemberORM).where(
            WorkspaceMemberORM.workspace_id == workspace_id,
            WorkspaceMemberORM.user_id == user_id,
        )

        if for_update:
            statement = statement.with_for_update()

        return self.db.scalar(statement)

    def get_member_with_user(
            self,
            workspace_id: str,
            user_id: str,
    ) -> tuple[WorkspaceMemberORM, UserORM] | None:
        statement = (
            select(WorkspaceMemberORM, UserORM)
            .join(
                UserORM,
                UserORM.id == WorkspaceMemberORM.user_id,
            )
            .where(
                WorkspaceMemberORM.workspace_id == workspace_id,
                WorkspaceMemberORM.user_id == user_id,
            )
        )

        return self.db.execute(statement).one_or_none()

    def update_member_role(
            self,
            membership: WorkspaceMemberORM,
            role: str,
    ) -> None:
        membership.role = role

    def delete_member(
            self,
            membership: WorkspaceMemberORM,
    ) -> None:
        self.db.delete(membership)

    def unassign_tasks(
            self,
            workspace_id: str,
            user_id: str,
    ) -> None:
        statement = (
            update(TaskORM)
            .where(
                TaskORM.workspace_id == workspace_id,
                TaskORM.assignee_id == user_id,
            )
            .values(assignee_id=None)
        )

        self.db.execute(statement)

    def transfer_ownership(
            self,
            workspace_id: str,
            current_owner_id: str,
            new_owner_id: str,
    ) -> None:
        self.db.execute(
            update(WorkspaceMemberORM)
            .where(
                WorkspaceMemberORM.workspace_id == workspace_id,
                WorkspaceMemberORM.user_id == current_owner_id,
            )
            .values(role="manager")
        )

        self.db.execute(
            update(WorkspaceMemberORM)
            .where(
                WorkspaceMemberORM.workspace_id == workspace_id,
                WorkspaceMemberORM.user_id == new_owner_id,
            )
            .values(role="owner")
        )

    def delete_workspace(
            self,
            workspace: WorkspaceORM,
    ) -> None:
        self.db.delete(workspace)

    def update_workspace_name(
            self,
            workspace: WorkspaceORM,
            name: str,
    ) -> None:
        workspace.name = name