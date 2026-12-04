from uuid import UUID

from pydantic import BaseModel


class MasterWorkloadResponse(BaseModel):
    """Response schema for master workload statistics."""

    master_id: UUID
    appointments_count: int
    workload_minutes: int


class PopularServiceResponse(BaseModel):
    """Response schema for popular services."""

    service_id: UUID
    service_name: str
    appointments_count: int


class CancellationStatisticsResponse(BaseModel):
    """Response schema for cancellation statistics."""

    total_appointments: int
    cancelled_appointments: int
    cancellation_rate: float


class RescheduleStatisticsResponse(BaseModel):
    """Response schema for rescheduling statistics."""

    total_appointments: int
    rescheduled_appointments: int
    reschedule_rate: float
