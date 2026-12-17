from fastapi import APIRouter, status, Depends, HTTPException
from app.api.dependencies import get_task_service
from app.schemas.task import TaskCreateSchema, TaskUpdateSchema, TaskSchema
from app.services.task import TaskService, TaskNotFound

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.get("")
def read_tasks(
        task_service: TaskService = Depends(get_task_service)
) -> list[TaskSchema]:
    return task_service.list_tasks()

@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
        payload: TaskCreateSchema,
        task_service: TaskService = Depends(get_task_service)
) -> TaskSchema:
    return task_service.create_task(task_create=payload)

@router.patch("/{task_id}")
def update_task(
        payload: TaskUpdateSchema,
        task_id: str,
        task_service: TaskService = Depends(get_task_service)
) -> TaskSchema:
    try:
        return task_service.update_task(task_id=task_id, task_update=payload)
    except TaskNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        ) from exc

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
        task_id: str,
        task_service: TaskService = Depends(get_task_service)
) -> None:
    try:
        return task_service.delete_task(task_id=task_id)
    except TaskNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        ) from exc