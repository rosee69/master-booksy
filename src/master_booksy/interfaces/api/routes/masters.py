from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.master import Master
from master_booksy.domain.exceptions import (
    DomainError,
    InvalidAppointmentStateError,
)
from master_booksy.interfaces.api.dependencies.auth import CurrentMaster
from master_booksy.interfaces.api.dependencies.services import (
    get_appointment_service,
)
from master_booksy.interfaces.api.schemas.appointment import AppointmentResponse
from master_booksy.services.appointment_service import AppointmentService

router = APIRouter(prefix="/masters", tags=["Masters"])

AppointmentServiceDep = Annotated[
    AppointmentService,
    Depends(get_appointment_service),
]


def to_appointment_response(appointment: Appointment) -> AppointmentResponse:
    """Convert a domain appointment entity into an API response schema."""
    return AppointmentResponse.model_validate(appointment)


def check_master_access(master_id: UUID, master: Master) -> None:
    """Ensure the authenticated master accesses only their own appointments."""
    if master.id != master_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access another master's appointments.",
        )


@router.get(
    "/{master_id}/appointments",
    response_model=list[AppointmentResponse],
)
async def get_master_appointments(
    master_id: UUID,
    target_date: Annotated[date, Query(alias="date")],
    master: CurrentMaster,
    service: AppointmentServiceDep,
) -> list[AppointmentResponse]:
    """Get appointments for the authenticated master on a specific date."""
    check_master_access(master_id, master)

    appointments = await service.get_master_appointments(
        master_id=master.id,
        target_date=target_date,
    )

    return [to_appointment_response(item) for item in appointments]


@router.post(
    "/{master_id}/appointments/{appointment_id}/confirm",
    response_model=AppointmentResponse,
)
async def confirm_appointment(
    master_id: UUID,
    appointment_id: UUID,
    master: CurrentMaster,
    service: AppointmentServiceDep,
) -> AppointmentResponse:
    """Confirm an appointment belonging to the authenticated master."""
    check_master_access(master_id, master)

    try:
        appointment = await service.confirm_appointment(
            appointment_id=appointment_id,
            master_id=master.id,
        )
        return to_appointment_response(appointment)
    except InvalidAppointmentStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DomainError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{master_id}/appointments/{appointment_id}/complete",
    response_model=AppointmentResponse,
)
async def complete_appointment(
    master_id: UUID,
    appointment_id: UUID,
    master: CurrentMaster,
    service: AppointmentServiceDep,
) -> AppointmentResponse:
    """Mark an appointment as completed."""
    check_master_access(master_id, master)

    try:
        appointment = await service.complete_appointment(
            appointment_id=appointment_id,
            master_id=master.id,
        )
        return to_appointment_response(appointment)
    except InvalidAppointmentStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DomainError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
