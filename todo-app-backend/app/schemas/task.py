from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

TaskTitle = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]

class TaskSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    completed: bool

class TaskCreateSchema(BaseModel):
    title: TaskTitle

class TaskUpdateSchema(BaseModel):
    title: TaskTitle | None = None
    completed: bool | None = None