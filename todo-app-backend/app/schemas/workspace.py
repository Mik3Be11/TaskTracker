from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints


WorkspaceName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=120,
    ),
]


class WorkspaceCreateSchema(BaseModel):
    name: WorkspaceName


class WorkspaceSchema(BaseModel):
    id: str
    name: str
    kind: Literal["personal", "group"]
    role: Literal["owner", "manager", "member"]
    created_at: datetime

class WorkspaceTransferOwnershipSchema(BaseModel):
    target_user_id: str

class WorkspaceUpdateSchema(BaseModel):
    name: WorkspaceName