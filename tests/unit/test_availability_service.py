from datetime import datetime, time, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.schedule import Schedule
from master_booksy.domain.entities.service import Service
from master_booksy.domain.entities.time_off import TimeOff
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.enums.service_category import ServiceCategory
from master_booksy.domain.exceptions import (
    AppointmentInPastError,
    MasterServiceMismatchError,
)
from master_booksy.services.availability_service import AvailabilityService

TZ = ZoneInfo("Asia/Bangkok")
TARGET_DATE = datetime.now(TZ).date() + timedelta(days=7)

MASTER_ID = uuid4()
USER_ID = uuid4()
SERVICE_ID = uuid4()
CLIENT_ID = uuid4()


def make_service() -> Service:
    return Service(
        id=SERVICE_ID,
        name="Haircut",
        category=ServiceCategory.HAIR_ATELIER,
        duration_minutes=60,
        price=500,
    )


def make_schedule(
    opens_at: time = time(9, 0),
    closes_at: time = time(12, 0),
) -> Schedule:
    return Schedule(
        id=uuid4(),
        master_id=MASTER_ID,
        weekday=TARGET_DATE.weekday(),
        opens_at=opens_at,
        closes_at=closes_at,
    )


def make_appointment(
    starts_at: datetime,
    ends_at: datetime,
    status: AppointmentStatus = AppointmentStatus.PENDING,
) -> Appointment:
    return Appointment(
        id=uuid4(),
        client_id=CLIENT_ID,
        master_id=MASTER_ID,
        service_id=SERVICE_ID,
        starts_at=starts_at,
        ends_at=ends_at,
        status=status,
    )


def make_service_under_test() -> tuple[AvailabilityService, dict]:
    master_repository = AsyncMock()
    service_repository = AsyncMock()
    schedule_repository = AsyncMock()
    time_off_repository = AsyncMock()
    appointment_repository = AsyncMock()

    master_repository.get_by_id.return_value = Master(
        id=MASTER_ID,
        user_id=USER_ID,
        display_name="Arun",
    )
    service_repository.get_active_by_master_id.return_value = [make_service()]
    schedule_repository.get_by_master_and_weekday.return_value = [make_schedule()]
    time_off_repository.get_by_master_and_period.return_value = []
    appointment_repository.get_by_master_and_period.return_value = []

    service = AvailabilityService(
        master_repository=master_repository,
        service_repository=service_repository,
        schedule_repository=schedule_repository,
        time_off_repository=time_off_repository,
        appointment_repository=appointment_repository,
    )

    repositories = {
        "master": master_repository,
        "service": service_repository,
        "schedule": schedule_repository,
        "time_off": time_off_repository,
        "appointment": appointment_repository,
    }

    return service, repositories


def make_datetime(hour: int, minute: int = 0) -> datetime:
    return datetime.combine(
        TARGET_DATE,
        time(hour, minute),
        tzinfo=TZ,
    )


@pytest.mark.asyncio
async def test_get_available_slots_returns_slots_with_15_minute_interval():
    service, _ = make_service_under_test()

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        TARGET_DATE,
    )

    assert slots == [
        make_datetime(9, 0),
        make_datetime(9, 15),
        make_datetime(9, 30),
        make_datetime(9, 45),
        make_datetime(10, 0),
        make_datetime(10, 15),
        make_datetime(10, 30),
        make_datetime(10, 45),
        make_datetime(11, 0),
    ]


@pytest.mark.asyncio
async def test_get_available_slots_excludes_active_appointments_but_ignores_cancelled():
    service, repositories = make_service_under_test()

    repositories["appointment"].get_by_master_and_period.return_value = [
        make_appointment(
            make_datetime(10),
            make_datetime(11),
        ),
        make_appointment(
            make_datetime(11),
            make_datetime(12),
            AppointmentStatus.CANCELLED,
        ),
    ]

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        TARGET_DATE,
    )

    assert slots == [
        make_datetime(9),
        make_datetime(11),
    ]


@pytest.mark.asyncio
async def test_get_available_slots_excludes_time_off():
    service, repositories = make_service_under_test()

    repositories["time_off"].get_by_master_and_period.return_value = [
        TimeOff(
            id=uuid4(),
            master_id=MASTER_ID,
            starts_at=make_datetime(10),
            ends_at=make_datetime(11),
            reason="Break",
        )
    ]

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        TARGET_DATE,
    )

    assert slots == [
        make_datetime(9),
        make_datetime(11),
    ]


@pytest.mark.asyncio
async def test_get_available_slots_respects_working_hours():
    service, repositories = make_service_under_test()

    repositories["schedule"].get_by_master_and_weekday.return_value = [
        make_schedule(
            opens_at=time(9, 0),
            closes_at=time(10, 30),
        )
    ]

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        TARGET_DATE,
    )

    assert slots == [
        make_datetime(9),
        make_datetime(9, 15),
        make_datetime(9, 30),
    ]

    assert all(slot.replace(tzinfo=None).time() < time(10, 30) for slot in slots)


@pytest.mark.asyncio
async def test_get_available_slots_returns_empty_for_inactive_master():
    service, repositories = make_service_under_test()

    repositories["master"].get_by_id.return_value = Master(
        id=MASTER_ID,
        user_id=USER_ID,
        display_name="Arun",
        is_active=False,
    )

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        TARGET_DATE,
    )

    assert slots == []

    repositories["service"].get_active_by_master_id.assert_not_awaited()
    repositories["schedule"].get_by_master_and_weekday.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_available_slots_raises_error_for_unavailable_service():
    service, repositories = make_service_under_test()

    repositories["service"].get_active_by_master_id.return_value = []

    with pytest.raises(MasterServiceMismatchError):
        await service.get_available_slots(
            MASTER_ID,
            SERVICE_ID,
            TARGET_DATE,
        )


@pytest.mark.asyncio
async def test_get_available_slots_excludes_past_slots():
    service, _ = make_service_under_test()

    yesterday = datetime.now(TZ).date() - timedelta(days=1)

    slots = await service.get_available_slots(
        MASTER_ID,
        SERVICE_ID,
        yesterday,
    )

    assert slots == []


@pytest.mark.asyncio
async def test_validate_slot_rejects_past_appointment():
    service, repositories = make_service_under_test()

    past_time = datetime.now(TZ) - timedelta(hours=1)

    with pytest.raises(AppointmentInPastError):
        await service.validate_slot(
            MASTER_ID,
            SERVICE_ID,
            past_time,
        )

    repositories["master"].get_by_id.assert_not_awaited()
