from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    get_current_user,
    get_current_workspace,
    get_workspace_service,
    require_workspace_manager,
    require_workspace_owner,
)
from app.models.user import UserORM
from app.models.workspace_member import WorkspaceMemberORM
from app.schemas.invitation import (
    WorkspaceMemberSchema,
    WorkspaceMemberUpdateSchema,
)
from app.schemas.workspace import (
    WorkspaceCreateSchema,
    WorkspaceSchema,
    WorkspaceTransferOwnershipSchema,
    WorkspaceUpdateSchema,
)
from app.services.workspace import (
    WorkspaceService,
    WorkspaceNotFound,
    WorkspaceMemberNotFound,
    WorkspacePermissionDenied,
)


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"],
)


@router.get("", response_model=list[WorkspaceSchema])
def read_workspaces(
        current_user: UserORM = Depends(get_current_user),
        workspace_service: WorkspaceService = Depends(get_workspace_service),
) -> list[WorkspaceSchema]:
    return workspace_service.list_user_workspaces(
        user_id=current_user.id
    )


@router.post(
    "",
    response_model=WorkspaceSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace(
        payload: WorkspaceCreateSchema,
        current_user: UserORM = Depends(get_current_user),
        workspace_service: WorkspaceService = Depends(get_workspace_service),
) -> WorkspaceSchema:
    return workspace_service.create_group_workspace(
        name=payload.name,
        user_id=current_user.id,
    )


@router.get(
    "/members",
    response_model=list[WorkspaceMemberSchema],
)
def read_workspace_members(
        current_membership: WorkspaceMemberORM = Depends(
            get_current_workspace
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> list[WorkspaceMemberSchema]:
    return workspace_service.list_workspace_members(
        workspace_id=current_membership.workspace_id
    )


@router.patch(
    "/members/{user_id}",
    response_model=WorkspaceMemberSchema,
)
def update_workspace_member(
        user_id: str,
        payload: WorkspaceMemberUpdateSchema,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_owner
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> WorkspaceMemberSchema:
    try:
        return workspace_service.update_member_role(
            workspace_id=current_membership.workspace_id,
            actor_id=current_membership.user_id,
            actor_role=current_membership.role,
            target_user_id=user_id,
            new_role=payload.role,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspaceMemberNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc


@router.delete(
    "/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_workspace_member(
        user_id: str,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_owner
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> None:
    try:
        workspace_service.remove_member(
            workspace_id=current_membership.workspace_id,
            actor_id=current_membership.user_id,
            actor_role=current_membership.role,
            target_user_id=user_id,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspaceMemberNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc


@router.post(
    "/leave",
    status_code=status.HTTP_204_NO_CONTENT,
)
def leave_workspace(
        current_membership: WorkspaceMemberORM = Depends(
            get_current_workspace
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> None:
    try:
        workspace_service.leave_workspace(
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            user_role=current_membership.role,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspaceMemberNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc


@router.post(
    "/transfer-ownership",
    response_model=WorkspaceMemberSchema,
)
def transfer_workspace_ownership(
        payload: WorkspaceTransferOwnershipSchema,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_owner
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> WorkspaceMemberSchema:
    try:
        return workspace_service.transfer_ownership(
            workspace_id=current_membership.workspace_id,
            current_owner_id=current_membership.user_id,
            target_user_id=payload.target_user_id,
            owner_role=current_membership.role,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspaceMemberNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc


@router.delete(
    "/current",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_current_workspace(
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_owner
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> None:
    try:
        workspace_service.delete_group_workspace(
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            user_role=current_membership.role,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

@router.patch("/current", response_model=WorkspaceSchema)
def update_current_workspace(
        payload: WorkspaceUpdateSchema,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_manager
        ),
        workspace_service: WorkspaceService = Depends(
            get_workspace_service
        ),
) -> WorkspaceSchema:
    try:
        return workspace_service.update_workspace_name(
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            name=payload.name,
        )
    except WorkspaceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionDenied as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc