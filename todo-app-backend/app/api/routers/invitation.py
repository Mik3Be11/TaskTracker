from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    get_current_user,
    get_current_workspace,
    get_invitation_service,
    require_workspace_manager,
)
from app.models.user import UserORM
from app.models.workspace_member import WorkspaceMemberORM
from app.schemas.invitation import (
    InvitationCreateSchema,
    InvitationCreateResponse,
    InvitationSchema,
    InvitationAcceptSchema,
)
from app.schemas.workspace import WorkspaceSchema
from app.services.invitation import (
    InvitationService,
    InvitationNotFound,
    InvitationPermissionDenied,
    InvitationAlreadyMember,
)


router = APIRouter(
    prefix="/invitations",
    tags=["Invitations"],
)


@router.post(
    "",
    response_model=InvitationCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_invitation(
        payload: InvitationCreateSchema,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_manager
        ),
        invitation_service: InvitationService = Depends(
            get_invitation_service
        ),
) -> InvitationCreateResponse:
    try:
        return invitation_service.create_invitation(
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            inviter_role=current_membership.role,
            invited_role=payload.role,
        )
    except InvitationPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[InvitationSchema],
)
def read_invitations(
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_manager
        ),
        invitation_service: InvitationService = Depends(
            get_invitation_service
        ),
) -> list[InvitationSchema]:
    return invitation_service.list_active_invitations(
        workspace_id=current_membership.workspace_id
    )


@router.delete(
    "/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_invitation(
        invitation_id: str,
        current_membership: WorkspaceMemberORM = Depends(
            require_workspace_manager
        ),
        invitation_service: InvitationService = Depends(
            get_invitation_service
        ),
) -> None:
    try:
        invitation_service.revoke_invitation(
            invitation_id=invitation_id,
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            user_role=current_membership.role,
        )
    except InvitationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvitationPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.post(
    "/accept",
    response_model=WorkspaceSchema,
)
def accept_invitation(
        payload: InvitationAcceptSchema,
        current_user: UserORM = Depends(get_current_user),
        invitation_service: InvitationService = Depends(
            get_invitation_service
        ),
) -> WorkspaceSchema:
    try:
        return invitation_service.accept_invitation(
            token=payload.token,
            user_id=current_user.id,
        )
    except InvitationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvitationAlreadyMember as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc