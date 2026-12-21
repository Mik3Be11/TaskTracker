from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints


class InvitationCreateSchema(BaseModel):
    role: Literal["manager", "member"]


class InvitationAcceptSchema(BaseModel):
    token: Annotated[
        str,
        StringConstraints(min_length=32, max_length=128),
    ]


class InvitationCreateResponse(BaseModel):
    token: str
    workspace_id: str
    role: Literal["manager", "member"]
    expires_at: datetime


class InvitationSchema(BaseModel):
    id: str
    workspace_id: str
    invited_by_id: str
    role: Literal["manager", "member"]
    created_at: datetime
    expires_at: datetime


class WorkspaceMemberSchema(BaseModel):
    user_id: str
    display_name: str
    telegram_username: str | None
    avatar_url: str | None
    role: Literal["owner", "manager", "member"]
    joined_at: datetime


class WorkspaceMemberUpdateSchema(BaseModel):
    role: Literal["manager", "member"]
