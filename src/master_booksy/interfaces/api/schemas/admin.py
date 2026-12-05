from datetime import datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from master_booksy.domain.enums.service_category import ServiceCategory


class MasterCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    display_name: str = Field(min_length=1, max_length=255)
    bio: str | None = None


class MasterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    display_name: str
    bio: str | None
    is_active: bool


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: ServiceCategory
    duration_minutes: int = Field(gt=0)
    price: int = Field(ge=0)
    description: str | None = None


class ServiceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    category: ServiceCategory
    duration_minutes: int = Field(gt=0)
    price: int = Field(ge=0)
    description: str | None = None


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    category: ServiceCategory
    duration_minutes: int
    price: int
    description: str | None
    is_active: bool


class ScheduleCreate(BaseModel):
    master_id: UUID
    weekday: int = Field(ge=0, le=6)
    opens_at: time
    closes_at: time


class ScheduleUpdate(BaseModel):
    master_id: UUID
    weekday: int = Field(ge=0, le=6)
    opens_at: time
    closes_at: time


class ScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    master_id: UUID
    weekday: int
    opens_at: time
    closes_at: time


class TimeOffCreate(BaseModel):
    master_id: UUID
    starts_at: datetime
    ends_at: datetime
    reason: str | None = Field(default=None, max_length=255)


class TimeOffUpdate(BaseModel):
    master_id: UUID
    starts_at: datetime
    ends_at: datetime
    reason: str | None = Field(default=None, max_length=255)


class TimeOffResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    master_id: UUID
    starts_at: datetime
    ends_at: datetime
    reason: str | None
