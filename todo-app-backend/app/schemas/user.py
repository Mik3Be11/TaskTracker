from datetime import datetime
from pydantic import BaseModel, ConfigDict


class UserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    telegram_username: str | None
    display_name: str
    avatar_url: str | None
    created_at: datetime
