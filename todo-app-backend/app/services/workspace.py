from sqlalchemy.orm import Session

from app.cache.redis_cache import RedisCacheBackend
from app.models.user import UserORM
from app.repositories.workspace import WorkspaceRepository
from app.schemas.invitation import WorkspaceMemberSchema
from app.schemas.workspace import WorkspaceSchema


class WorkspaceNotFound(Exception):
    """Рабочее пространство не найдено"""


class WorkspaceMemberNotFound(Exception):
    """Участник рабочего пространства не найден"""


class WorkspacePermissionDenied(Exception):
    """Недостаточно прав для операции"""


class WorkspaceService:
    def __init__(
            self,
            db: Session,
            cache: RedisCacheBackend,
            task_cache_key: str,
            categories_cache_key: str,
    ) -> None:
        self.db = db
        self.workspace_repository = WorkspaceRepository(db)
        self.cache = cache
        self.task_cache_key = task_cache_key
        self.categories_cache_key = categories_cache_key

    def _invalidate_workspace_cache(
            self,
            workspace_id: str,
            include_categories: bool = False,
    ) -> None:
        self.cache.delete(f"{self.task_cache_key}:{workspace_id}")

        if include_categories:
            self.cache.delete(f"{self.categories_cache_key}:{workspace_id}")

    def list_user_workspaces(
            self,
            user_id: str,
    ) -> list[WorkspaceSchema]:
        workspaces = self.workspace_repository.get_user_workspaces(
            user_id=user_id
        )

        return [
            WorkspaceSchema(
                id=workspace.id,
                name=workspace.name,
                kind=workspace.kind,
                role=role,
                created_at=workspace.created_at,
            )
            for workspace, role in workspaces
        ]

    def create_group_workspace(
            self,
            name: str,
            user_id: str,
    ) -> WorkspaceSchema:
        try:
            workspace = self.workspace_repository.create_group_workspace(
                name=name,
                user_id=user_id,
            )
            self.db.commit()
            self.db.refresh(workspace)

            return WorkspaceSchema(
                id=workspace.id,
                name=workspace.name,
                kind=workspace.kind,
                role="owner",
                created_at=workspace.created_at,
            )
        except Exception:
            self.db.rollback()
            raise

    def list_workspace_members(
            self,
            workspace_id: str,
    ) -> list[WorkspaceMemberSchema]:
        members = self.workspace_repository.get_workspace_members(
            workspace_id=workspace_id
        )

        return [
            WorkspaceMemberSchema(
                user_id=membership.user_id,
                display_name=user.display_name,
                telegram_username=user.telegram_username,
                avatar_url=user.avatar_url,
                role=membership.role,
                joined_at=membership.joined_at,
            )
            for membership, user in members
        ]

    def update_member_role(
            self,
            workspace_id: str,
            actor_id: str,
            actor_role: str,
            target_user_id: str,
            new_role: str,
    ) -> WorkspaceMemberSchema:
        if actor_role != "owner":
            raise WorkspacePermissionDenied(
                "Only the owner can change member roles"
            )

        if actor_id == target_user_id:
            raise WorkspacePermissionDenied(
                "Use ownership transfer to change your own role"
            )

        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None or workspace.kind != "group":
                raise WorkspaceNotFound("Workspace not found")

            actor_membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=actor_id,
                for_update=True,
            )

            if actor_membership is None or actor_membership.role != "owner":
                raise WorkspacePermissionDenied(
                    "Only the current workspace owner can change member roles"
                )

            membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=target_user_id,
                for_update=True,
            )

            if membership is None:
                raise WorkspaceMemberNotFound("Member not found")

            if membership.role == "owner":
                raise WorkspacePermissionDenied(
                    "The owner's role can only be changed by transferring ownership"
                )

            self.workspace_repository.update_member_role(
                membership=membership,
                role=new_role,
            )

            self.db.commit()

            result = self.workspace_repository.get_member_with_user(
                workspace_id=workspace_id,
                user_id=target_user_id,
            )

            if result is None:
                raise WorkspaceMemberNotFound("Member not found")

            updated_membership, user = result

            return WorkspaceMemberSchema(
                user_id=updated_membership.user_id,
                display_name=user.display_name,
                telegram_username=user.telegram_username,
                avatar_url=user.avatar_url,
                role=updated_membership.role,
                joined_at=updated_membership.joined_at,
            )
        except Exception:
            self.db.rollback()
            raise

    def remove_member(
            self,
            workspace_id: str,
            actor_id: str,
            actor_role: str,
            target_user_id: str,
    ) -> None:
        if actor_role != "owner":
            raise WorkspacePermissionDenied(
                "Only the owner can remove workspace members"
            )

        if actor_id == target_user_id:
            raise WorkspacePermissionDenied(
                "Transfer ownership before leaving the workspace"
            )

        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None or workspace.kind != "group":
                raise WorkspaceNotFound("Workspace not found")

            actor_membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=actor_id,
                for_update=True,
            )

            if actor_membership is None or actor_membership.role != "owner":
                raise WorkspacePermissionDenied(
                    "Only the current workspace owner can remove members"
                )

            membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=target_user_id,
                for_update=True,
            )

            if membership is None:
                raise WorkspaceMemberNotFound("Member not found")

            if membership.role == "owner":
                raise WorkspacePermissionDenied(
                    "The owner cannot be removed"
                )

            self.workspace_repository.unassign_tasks(
                workspace_id=workspace_id,
                user_id=target_user_id,
            )
            self.workspace_repository.delete_member(membership)

            self.db.commit()
            self._invalidate_workspace_cache(workspace_id)
        except Exception:
            self.db.rollback()
            raise

    def leave_workspace(
            self,
            workspace_id: str,
            user_id: str,
            user_role: str,
    ) -> None:
        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None or workspace.kind != "group":
                raise WorkspacePermissionDenied(
                    "You cannot leave a personal workspace"
                )

            membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=user_id,
                for_update=True,
            )

            if membership is None:
                raise WorkspaceMemberNotFound("Membership not found")

            if user_role == "owner" or membership.role == "owner":
                raise WorkspacePermissionDenied(
                    "Transfer ownership before leaving the workspace"
                )

            self.workspace_repository.unassign_tasks(
                workspace_id=workspace_id,
                user_id=user_id,
            )
            self.workspace_repository.delete_member(membership)

            self.db.commit()
            self._invalidate_workspace_cache(workspace_id)
        except Exception:
            self.db.rollback()
            raise

    def transfer_ownership(
            self,
            workspace_id: str,
            current_owner_id: str,
            target_user_id: str,
            owner_role: str,
    ) -> WorkspaceMemberSchema:
        if owner_role != "owner":
            raise WorkspacePermissionDenied(
                "Only the owner can transfer ownership"
            )

        if current_owner_id == target_user_id:
            raise WorkspacePermissionDenied(
                "You are already the owner"
            )

        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None or workspace.kind != "group":
                raise WorkspaceNotFound("Workspace not found")

            current_owner = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=current_owner_id,
                for_update=True,
            )

            target_member = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=target_user_id,
                for_update=True,
            )

            if current_owner is None or current_owner.role != "owner":
                raise WorkspacePermissionDenied(
                    "You are not the workspace owner"
                )

            if target_member is None:
                raise WorkspaceMemberNotFound("Target member not found")

            self.workspace_repository.transfer_ownership(
                workspace_id=workspace_id,
                current_owner_id=current_owner_id,
                new_owner_id=target_user_id,
            )

            self.db.commit()

            result = self.workspace_repository.get_member_with_user(
                workspace_id=workspace_id,
                user_id=target_user_id,
            )

            if result is None:
                raise WorkspaceMemberNotFound("Target member not found")

            membership, user = result

            return WorkspaceMemberSchema(
                user_id=membership.user_id,
                display_name=user.display_name,
                telegram_username=user.telegram_username,
                avatar_url=user.avatar_url,
                role="owner",
                joined_at=membership.joined_at,
            )
        except Exception:
            self.db.rollback()
            raise

    def delete_group_workspace(
            self,
            workspace_id: str,
            user_id: str,
            user_role: str,
    ) -> None:
        if user_role != "owner":
            raise WorkspacePermissionDenied(
                "Only the owner can delete a workspace"
            )

        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None or workspace.kind != "group":
                raise WorkspaceNotFound("Group workspace not found")

            membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=user_id,
            )

            if membership is None or membership.role != "owner":
                raise WorkspacePermissionDenied(
                    "You are not the workspace owner"
                )

            self.workspace_repository.delete_workspace(workspace)
            self.db.commit()
            self._invalidate_workspace_cache(
                workspace_id,
                include_categories=True,
            )
        except Exception:
            self.db.rollback()
            raise

    def update_workspace_name(
            self,
            workspace_id: str,
            user_id: str,
            name: str,
    ) -> WorkspaceSchema:
        try:
            workspace = self.workspace_repository.get_workspace(
                workspace_id=workspace_id,
                for_update=True,
            )

            if workspace is None:
                raise WorkspaceNotFound("Workspace not found")

            membership = self.workspace_repository.get_member(
                workspace_id=workspace_id,
                user_id=user_id,
                for_update=True,
            )

            if membership is None or membership.role not in ("owner", "manager"):
                raise WorkspacePermissionDenied(
                    "Only workspace owners and managers can rename it"
                )

            self.workspace_repository.update_workspace_name(
                workspace=workspace,
                name=name,
            )

            self.db.commit()
            self.db.refresh(workspace)

            return WorkspaceSchema(
                id=workspace.id,
                name=workspace.name,
                kind=workspace.kind,
                role=membership.role,
                created_at=workspace.created_at,
            )
        except Exception:
            self.db.rollback()
            raise