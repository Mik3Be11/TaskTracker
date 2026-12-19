from typing import Annotated
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from pydantic.v1.class_validators import ValidatorListDict

CategoryName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]

class CategorySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str

class CategoryCreateSchema(BaseModel):
    name: CategoryName

class CategoryUpdateSchema(BaseModel):
    name: CategoryName | None = None

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Name can't be null")
        return self