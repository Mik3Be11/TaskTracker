from fastapi import APIRouter, status, Depends, HTTPException
from app.api.dependencies import get_category_service
from app.schemas.category import CategorySchema, CategoryCreateSchema, CategoryUpdateSchema
from app.services.category import CategoryService, CategoryNotFound

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("")
def read_categories(
        category_service: CategoryService = Depends(get_category_service)
) -> list[CategorySchema]:
    return category_service.list_categories()

@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(
        payload: CategoryCreateSchema,
        category_service: CategoryService = Depends(get_category_service)
) -> CategorySchema:
    return category_service.create_category(category_create=payload)

@router.patch("/{category_id}")
def update_category(
        payload: CategoryUpdateSchema,
        category_id: str,
        category_service: CategoryService = Depends(get_category_service)
) -> CategorySchema:
    try:
        return category_service.update_category(category_id=category_id, category_update=payload)
    except CategoryNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        ) from exc

@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
        category_id: str,
        category_service: CategoryService = Depends(get_category_service)
) -> None:
    try:
        return category_service.delete_category(category_id=category_id)
    except CategoryNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        ) from exc