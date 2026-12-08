
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# ==============================
# CASE PARTY SCHEMAS
# ==============================

class CasePartyCreate(BaseModel):
    party_type: str = Field(min_length=1, max_length=50)
    party_name: str = Field(min_length=1, max_length=255)
    advocate_name: str | None = None
    advocate_email: str | None = None
    advocate_phone: str | None = None
    address: str | None = None


class CasePartyUpdate(BaseModel):
    party_type: str | None = Field(default=None, min_length=1, max_length=50)
    party_name: str | None = Field(default=None, min_length=1, max_length=255)
    advocate_name: str | None = None
    advocate_email: str | None = None
    advocate_phone: str | None = None
    address: str | None = None


class CasePartyResponse(CasePartyCreate):
    id: int
    case_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================
# CASE HEARING SCHEMAS
# ==============================

class CaseHearingCreate(BaseModel):
    hearing_date: date
    judge_name: str | None = None
    hearing_stage: str | None = None
    purpose: str | None = None
    outcome: str | None = None
    next_hearing_date: date | None = None
    remarks: str | None = None


class CaseHearingUpdate(BaseModel):
    hearing_date: date | None = None
    judge_name: str | None = None
    hearing_stage: str | None = None
    purpose: str | None = None
    outcome: str | None = None
    next_hearing_date: date | None = None
    remarks: str | None = None


class CaseHearingResponse(CaseHearingCreate):
    id: int
    case_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================
# CASE CORRESPONDENCE SCHEMAS
# ==============================

class CaseCorrespondenceCreate(BaseModel):
    reference_number: str | None = None
    correspondence_type: str = Field(min_length=1, max_length=100)
    subject: str = Field(min_length=1, max_length=255)
    sender: str | None = None
    recipient: str | None = None
    correspondence_date: date | None = None
    description: str | None = None
    document_id: int | None = None


class CaseCorrespondenceUpdate(BaseModel):
    reference_number: str | None = None
    correspondence_type: str | None = Field(default=None, min_length=1, max_length=100)
    subject: str | None = Field(default=None, min_length=1, max_length=255)
    sender: str | None = None
    recipient: str | None = None
    correspondence_date: date | None = None
    description: str | None = None
    document_id: int | None = None


class CaseCorrespondenceResponse(CaseCorrespondenceCreate):
    id: int
    case_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
