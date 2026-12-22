from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    model_validator,
)


TaskTitle = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]

TaskDescription = Annotated[
    str,
    StringConstraints(
        max_length=5000,
    ),
]

TaskPriority = Literal["low", "medium", "high"]


class TaskSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    completed: bool
    description: str | None
    due_date: date | None
    priority: TaskPriority
    workspace_id: str
    created_by_id: str
    assignee_id: str | None
    category_id: str | None


class TaskSummarySchema(BaseModel):
    total: int
    active: int
    completed: int


class TaskCreateSchema(BaseModel):
    title: TaskTitle
    description: TaskDescription | None = None
    due_date: date | None = None
    priority: TaskPriority = "medium"
    category_id: str | None = None
    assignee_id: str | None = None


class TaskUpdateSchema(BaseModel):
    title: TaskTitle | None = None
    completed: bool | None = None
    description: TaskDescription | None = None
    due_date: date | None = None
    priority: TaskPriority | None = None
    category_id: str | None = None
    assignee_id: str | None = None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field in ("title", "completed", "priority"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} can't be null")

        return self
