from datetime import datetime
from pydantic import BaseModel, ConfigDict, StringConstraints
from typing import Annotated


class UserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    telegram_username: str | None
    display_name: str
    avatar_url: str | None
    created_at: datetime

UserDisplayName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=255,
    ),
]


class UserUpdateSchema(BaseModel):
    display_name: UserDisplayName
