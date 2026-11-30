from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from master_booksy.interfaces.api.dependencies.services import (
    AvailabilityServiceDep,
)

router = APIRouter(prefix="/slots", tags=["Availability"])


@router.get("", response_model=list[datetime])
async def get_available_slots(
    master_id: Annotated[UUID, Query(alias="master")],
    service_id: Annotated[UUID, Query(alias="service")],
    target_date: Annotated[date, Query(alias="date")],
    availability_service: AvailabilityServiceDep,
) -> list[datetime]:
    """Get available appointment slots for a master, service, and date."""

    try:
        return await availability_service.get_available_slots(
            master_id=master_id,
            service_id=service_id,
            target_date=target_date,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
