from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.exceptions import (
    AppointmentInPastError,
    DomainError,
    InvalidAppointmentStateError,
    MasterServiceMismatchError,
    OutsideWorkingHoursError,
    ScheduleExceptionError,
    SlotUnavailableError,
)
from master_booksy.interfaces.api.dependencies.auth import CurrentClient
from master_booksy.interfaces.api.dependencies.services import (
    get_appointment_service,
)
from master_booksy.interfaces.api.schemas.appointment import (
    AppointmentCreate,
    AppointmentReschedule,
    AppointmentResponse,
)
from master_booksy.services.appointment_service import AppointmentService

router = APIRouter(prefix="/appointments", tags=["Appointments"])

AppointmentServiceDep = Annotated[
    AppointmentService,
    Depends(get_appointment_service),
]


def to_appointment_response(appointment: Appointment) -> AppointmentResponse:
    """Convert a domain appointment entity into an API response schema."""
    return AppointmentResponse.model_validate(appointment)


@router.get(
    "",
    response_model=list[AppointmentResponse],
)
async def get_client_appointments(
    client: CurrentClient,
    service: AppointmentServiceDep,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    appointment_status: Annotated[
        AppointmentStatus | None,
        Query(alias="status"),
    ] = None,
) -> list[AppointmentResponse]:
    """Get the authenticated client's appointments with optional filters."""

    try:
        appointments = await service.get_client_appointments(
            client_id=client.id,
            date_from=date_from,
            date_to=date_to,
            status=appointment_status,
        )
        return [to_appointment_response(appointment) for appointment in appointments]

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_appointment(
    data: AppointmentCreate,
    client: CurrentClient,
    service: AppointmentServiceDep,
) -> AppointmentResponse:
    """Create an appointment for the authenticated client."""

    try:
        appointment = await service.create_appointment(
            client_id=client.id,
            master_id=data.master_id,
            service_id=data.service_id,
            starts_at=data.starts_at,
        )
        return to_appointment_response(appointment)

    except (
        AppointmentInPastError,
        OutsideWorkingHoursError,
        ScheduleExceptionError,
        MasterServiceMismatchError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except (SlotUnavailableError, InvalidAppointmentStateError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except DomainError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post(
    "/{appointment_id}/cancel",
    response_model=AppointmentResponse,
)
async def cancel_appointment(
    appointment_id: UUID,
    client: CurrentClient,
    service: AppointmentServiceDep,
) -> AppointmentResponse:
    """Cancel an appointment belonging to the authenticated client."""

    try:
        appointment = await service.cancel_appointment(
            appointment_id=appointment_id,
            client_id=client.id,
        )
        return to_appointment_response(appointment)

    except InvalidAppointmentStateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except DomainError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{appointment_id}/reschedule",
    response_model=AppointmentResponse,
)
async def reschedule_appointment(
    appointment_id: UUID,
    data: AppointmentReschedule,
    client: CurrentClient,
    service: AppointmentServiceDep,
) -> AppointmentResponse:
    """Reschedule an appointment belonging to the authenticated client."""

    try:
        appointment = await service.reschedule_appointment(
            appointment_id=appointment_id,
            client_id=client.id,
            new_starts_at=data.starts_at,
        )
        return to_appointment_response(appointment)

    except (
        AppointmentInPastError,
        OutsideWorkingHoursError,
        ScheduleExceptionError,
        MasterServiceMismatchError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except (SlotUnavailableError, InvalidAppointmentStateError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except DomainError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
