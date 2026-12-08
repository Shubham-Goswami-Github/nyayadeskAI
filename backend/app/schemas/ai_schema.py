
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class AIChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=5000
    )
    chat_mode: str = Field(
        default="general",
        pattern="^(general|district|case)$"
    )
    session_id: int | None = None
    district_id: int | None = None
    case_id: int | None = None


class AIChatResponse(BaseModel):
    response: str
    model: str
    session_id: int | None = None


class ChatSessionResponse(BaseModel):
    id: int
    chat_mode: str
    title: str | None = None
    district_id: int | None = None
    case_id: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    model: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
