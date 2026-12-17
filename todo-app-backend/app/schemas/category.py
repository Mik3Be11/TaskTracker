from typing import Annotated
from pydantic import BaseModel, ConfigDict, StringConstraints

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