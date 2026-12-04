from datetime import datetime
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from master_booksy.services.analytics_service import AnalyticsService

TZ = ZoneInfo("Asia/Bangkok")

PERIOD_START = datetime(2026, 8, 10, 0, 0, tzinfo=TZ)
PERIOD_END = datetime(2026, 8, 17, 0, 0, tzinfo=TZ)


@pytest.fixture
def analytics_repository():
    return AsyncMock()


@pytest.fixture
def service(analytics_repository):
    return AnalyticsService(analytics_repository)


@pytest.mark.asyncio
async def test_get_weekly_master_workload(service, analytics_repository):
    expected = [
        {
            "master_id": uuid4(),
            "appointments_count": 5,
            "workload_minutes": 300,
        }
    ]
    analytics_repository.get_weekly_master_workload.return_value = expected

    result = await service.get_weekly_master_workload(
        PERIOD_START,
        PERIOD_END,
    )

    assert result == expected
    analytics_repository.get_weekly_master_workload.assert_awaited_once_with(
        PERIOD_START,
        PERIOD_END,
    )


@pytest.mark.asyncio
async def test_get_popular_services(service, analytics_repository):
    expected = [
        {
            "service_id": uuid4(),
            "service_name": "Haircut",
            "appointments_count": 10,
        }
    ]
    analytics_repository.get_popular_services.return_value = expected

    result = await service.get_popular_services(
        PERIOD_START,
        PERIOD_END,
    )

    assert result == expected
    analytics_repository.get_popular_services.assert_awaited_once_with(
        PERIOD_START,
        PERIOD_END,
    )


@pytest.mark.asyncio
async def test_get_cancellation_statistics(service, analytics_repository):
    analytics_repository.get_appointment_counts.return_value = {
        "total": 20,
        "cancelled": 3,
    }

    result = await service.get_cancellation_statistics(
        PERIOD_START,
        PERIOD_END,
    )

    assert result == {
        "total_appointments": 20,
        "cancelled_appointments": 3,
        "cancellation_rate": 15.0,
    }


@pytest.mark.asyncio
async def test_get_cancellation_statistics_without_appointments(
    service,
    analytics_repository,
):
    analytics_repository.get_appointment_counts.return_value = {
        "total": 0,
        "cancelled": 0,
    }

    result = await service.get_cancellation_statistics(
        PERIOD_START,
        PERIOD_END,
    )

    assert result["cancellation_rate"] == 0.0


@pytest.mark.asyncio
async def test_get_reschedule_statistics(service, analytics_repository):
    analytics_repository.get_appointment_counts.return_value = {
        "total": 20,
        "cancelled": 2,
    }
    analytics_repository.get_rescheduled_appointments_count.return_value = 4

    result = await service.get_reschedule_statistics(
        PERIOD_START,
        PERIOD_END,
    )

    assert result == {
        "total_appointments": 20,
        "rescheduled_appointments": 4,
        "reschedule_rate": 20.0,
    }


@pytest.mark.asyncio
async def test_get_reschedule_statistics_without_appointments(
    service,
    analytics_repository,
):
    analytics_repository.get_appointment_counts.return_value = {
        "total": 0,
        "cancelled": 0,
    }
    analytics_repository.get_rescheduled_appointments_count.return_value = 0

    result = await service.get_reschedule_statistics(
        PERIOD_START,
        PERIOD_END,
    )

    assert result["reschedule_rate"] == 0.0


@pytest.mark.asyncio
async def test_rejects_naive_period_start(service, analytics_repository):
    with pytest.raises(ValueError, match="Period start must be timezone-aware"):
        await service.get_popular_services(
            datetime(2026, 8, 10),
            PERIOD_END,
        )

    analytics_repository.get_popular_services.assert_not_awaited()


@pytest.mark.asyncio
async def test_rejects_invalid_period(service, analytics_repository):
    with pytest.raises(ValueError, match="earlier than"):
        await service.get_weekly_master_workload(
            PERIOD_END,
            PERIOD_START,
        )

    analytics_repository.get_weekly_master_workload.assert_not_awaited()
