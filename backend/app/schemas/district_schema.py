
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DistrictResponse(BaseModel):
    id: int
    name: str
    code: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class DistrictUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    code: str | None = Field(default=None, min_length=1, max_length=10)
    is_active: bool | None = None


class DistrictAssignmentResponse(BaseModel):
    id: int
    user_id: int
    district_id: int
    assigned_at: datetime

    model_config = ConfigDict(from_attributes=True)
