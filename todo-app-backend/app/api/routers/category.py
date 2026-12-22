from fastapi import APIRouter, status, Depends, HTTPException
from app.api.dependencies import (
    get_category_service,
    get_current_workspace,
    require_workspace_manager,
)
from app.models.workspace_member import WorkspaceMemberORM
from app.schemas.category import (
    CategorySchema,
    CategoryCreateSchema,
    CategoryUpdateSchema,
)
from app.services.category import CategoryService, CategoryNotFound



router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("")
def read_categories(
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        category_service: CategoryService = Depends(get_category_service),
) -> list[CategorySchema]:
    return category_service.list_categories(
        workspace_id=current_membership.workspace_id
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(
        payload: CategoryCreateSchema,
        current_membership: WorkspaceMemberORM = Depends(require_workspace_manager),
        category_service: CategoryService = Depends(get_category_service),
) -> CategorySchema:
    return category_service.create_category(
        category_create=payload,
        workspace_id=current_membership.workspace_id,
    )


@router.patch("/{category_id}")
def update_category(
        payload: CategoryUpdateSchema,
        category_id: str,
        current_membership: WorkspaceMemberORM = Depends(require_workspace_manager),
        category_service: CategoryService = Depends(get_category_service),
) -> CategorySchema:
    try:
        return category_service.update_category(
            category_id=category_id,
            category_update=payload,
            workspace_id=current_membership.workspace_id,
        )
    except CategoryNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
        category_id: str,
        current_membership: WorkspaceMemberORM = Depends(require_workspace_manager),
        category_service: CategoryService = Depends(get_category_service),
) -> None:
    try:
        return category_service.delete_category(
            category_id=category_id,
            workspace_id=current_membership.workspace_id,
        )
    except CategoryNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc