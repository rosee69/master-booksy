from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from master_booksy.domain.enums.appointment_status import AppointmentStatus


class AppointmentCreate(BaseModel):
    """Request schema for creating an appointment."""

    master_id: UUID
    service_id: UUID
    starts_at: datetime


class AppointmentReschedule(BaseModel):
    """Request schema for rescheduling an appointment."""

    starts_at: datetime


class AppointmentResponse(BaseModel):
    """Response schema for an appointment."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    master_id: UUID
    client_id: UUID
    service_id: UUID
    starts_at: datetime
    ends_at: datetime
    price_at_booking: int
    status: AppointmentStatus
