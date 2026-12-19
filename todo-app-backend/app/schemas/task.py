from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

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

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("Title can't be null")
        if "completed" in self.model_fields_set and self.completed is None:
            raise ValueError("Completed field can't be null")
        return self