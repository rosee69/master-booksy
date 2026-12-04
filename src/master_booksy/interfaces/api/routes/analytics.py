from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from master_booksy.interfaces.api.dependencies.auth import CurrentAdmin
from master_booksy.interfaces.api.dependencies.services import AnalyticsServiceDep
from master_booksy.interfaces.api.schemas.analytics import (
    CancellationStatisticsResponse,
    MasterWorkloadResponse,
    PopularServiceResponse,
    RescheduleStatisticsResponse,
)

router = APIRouter(prefix="/admin/analytics", tags=["Analytics"])


def get_period(
    date_from: date,
    date_to: date,
    timezone: str,
) -> tuple[datetime, datetime]:
    """Convert inclusive dates into a timezone-aware period."""
    if date_from > date_to:
        raise ValueError("Start date must not be later than end date.")

    from zoneinfo import ZoneInfo

    tz = ZoneInfo(timezone)

    period_start = datetime.combine(date_from, time.min, tzinfo=tz)
    period_end = datetime.combine(
        date_to + timedelta(days=1),
        time.min,
        tzinfo=tz,
    )

    return period_start, period_end


@router.get(
    "/weekly-workload",
    response_model=list[MasterWorkloadResponse],
)
async def get_weekly_master_workload(
    _: CurrentAdmin,
    service: AnalyticsServiceDep,
    date_from: Annotated[date, Query()],
    date_to: Annotated[date, Query()],
) -> list[MasterWorkloadResponse]:
    """Get master workload for a selected week."""
    from master_booksy.config import settings

    try:
        period_start, period_end = get_period(
            date_from,
            date_to,
            settings.timezone,
        )
        result = await service.get_weekly_master_workload(
            period_start,
            period_end,
        )
        return [MasterWorkloadResponse.model_validate(item) for item in result]
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/popular-services",
    response_model=list[PopularServiceResponse],
)
async def get_popular_services(
    _: CurrentAdmin,
    service: AnalyticsServiceDep,
    date_from: Annotated[date, Query()],
    date_to: Annotated[date, Query()],
) -> list[PopularServiceResponse]:
    """Get popular services for a selected period."""
    from master_booksy.config import settings

    try:
        period_start, period_end = get_period(
            date_from,
            date_to,
            settings.timezone,
        )
        result = await service.get_popular_services(
            period_start,
            period_end,
        )
        return [PopularServiceResponse.model_validate(item) for item in result]
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/cancellations",
    response_model=CancellationStatisticsResponse,
)
async def get_cancellation_statistics(
    _: CurrentAdmin,
    service: AnalyticsServiceDep,
    date_from: Annotated[date, Query()],
    date_to: Annotated[date, Query()],
) -> CancellationStatisticsResponse:
    """Get cancellation statistics for a selected period."""
    from master_booksy.config import settings

    try:
        period_start, period_end = get_period(
            date_from,
            date_to,
            settings.timezone,
        )
        result = await service.get_cancellation_statistics(
            period_start,
            period_end,
        )
        return CancellationStatisticsResponse.model_validate(result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/reschedules",
    response_model=RescheduleStatisticsResponse,
)
async def get_reschedule_statistics(
    _: CurrentAdmin,
    service: AnalyticsServiceDep,
    date_from: Annotated[date, Query()],
    date_to: Annotated[date, Query()],
) -> RescheduleStatisticsResponse:
    """Get rescheduling statistics for a selected period."""
    from master_booksy.config import settings

    try:
        period_start, period_end = get_period(
            date_from,
            date_to,
            settings.timezone,
        )
        result = await service.get_reschedule_statistics(
            period_start,
            period_end,
        )
        return RescheduleStatisticsResponse.model_validate(result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
