from datetime import date
from typing import Literal

from fastapi import APIRouter, status, Depends, HTTPException, Query

from app.api.dependencies import get_current_workspace, get_task_service
from app.models.workspace_member import WorkspaceMemberORM
from app.schemas.task import (
    TaskCreateSchema,
    TaskUpdateSchema,
    TaskSchema,
    TaskSummarySchema,
)
from app.services.task import (
    TaskService,
    TaskNotFound,
    TaskPermissionDenied,
)


router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/summary", response_model=TaskSummarySchema)
def read_task_summary(
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        task_service: TaskService = Depends(get_task_service),
) -> TaskSummarySchema:
    return task_service.get_summary(
        workspace_id=current_membership.workspace_id
    )


@router.get("", response_model=list[TaskSchema])
def read_tasks(
        completed: bool | None = None,
        priority: Literal["low", "medium", "high"] | None = None,
        assignee_id: str | None = None,
        category_id: str | None = None,
        due_before: date | None = None,
        due_after: date | None = None,
        search: str | None = Query(default=None, max_length=200),
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        task_service: TaskService = Depends(get_task_service),
) -> list[TaskSchema]:
    return task_service.list_tasks(
        workspace_id=current_membership.workspace_id,
        completed=completed,
        priority=priority,
        assignee_id=assignee_id,
        category_id=category_id,
        due_before=due_before,
        due_after=due_after,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
        payload: TaskCreateSchema,
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        task_service: TaskService = Depends(get_task_service),
) -> TaskSchema:
    try:
        return task_service.create_task(
            task_create=payload,
            workspace_id=current_membership.workspace_id,
            created_by_id=current_membership.user_id,
            role=current_membership.role,
        )
    except TaskPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.patch("/{task_id}")
def update_task(
        payload: TaskUpdateSchema,
        task_id: str,
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        task_service: TaskService = Depends(get_task_service),
) -> TaskSchema:
    try:
        return task_service.update_task(
            task_id=task_id,
            task_update=payload,
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            role=current_membership.role,
        )
    except TaskPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except TaskNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
        task_id: str,
        current_membership: WorkspaceMemberORM = Depends(get_current_workspace),
        task_service: TaskService = Depends(get_task_service),
) -> None:
    try:
        task_service.delete_task(
            task_id=task_id,
            workspace_id=current_membership.workspace_id,
            user_id=current_membership.user_id,
            role=current_membership.role,
        )
    except TaskPermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except TaskNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
