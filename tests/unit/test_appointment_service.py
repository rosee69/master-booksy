from datetime import datetime
from types import TracebackType
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.service import Service
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.enums.service_category import ServiceCategory
from master_booksy.domain.exceptions import (
    DomainError,
    InvalidAppointmentStateError,
)
from master_booksy.services.appointment_service import AppointmentService

TZ = ZoneInfo("Asia/Bangkok")

MASTER_ID = uuid4()
OTHER_MASTER_ID = uuid4()
CLIENT_ID = uuid4()
SERVICE_ID = uuid4()
APPOINTMENT_ID = uuid4()


class FakeUnitOfWork:
    async def __aenter__(self) -> "FakeUnitOfWork":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        return None


def make_appointment(
    status: AppointmentStatus = AppointmentStatus.PENDING,
) -> Appointment:
    return Appointment(
        id=APPOINTMENT_ID,
        client_id=CLIENT_ID,
        master_id=MASTER_ID,
        service_id=SERVICE_ID,
        starts_at=datetime(2026, 11, 30, 9, 0, tzinfo=TZ),
        ends_at=datetime(2026, 11, 30, 10, 0, tzinfo=TZ),
        status=status,
        price_at_booking=500,
    )


def make_service_under_test(
    appointment: Appointment,
) -> tuple[AppointmentService, dict[str, AsyncMock]]:
    master_repository = AsyncMock()
    client_repository = AsyncMock()
    service_repository = AsyncMock()
    appointment_repository = AsyncMock()
    reschedule_repository = AsyncMock()
    availability_service = AsyncMock()

    master_repository.get_by_id_for_update.return_value = Master(
        id=MASTER_ID,
        user_id=uuid4(),
        display_name="Arun",
    )

    appointment_repository.get_by_id.return_value = appointment
    appointment_repository.update.return_value = appointment

    service = AppointmentService(
        master_repository=master_repository,
        client_repository=client_repository,
        service_repository=service_repository,
        appointment_repository=appointment_repository,
        availability_service=availability_service,
        reschedule_repository=reschedule_repository,
        unit_of_work=FakeUnitOfWork(),
    )

    repositories = {
        "master": master_repository,
        "appointment": appointment_repository,
        "reschedule": reschedule_repository,
    }

    return service, repositories


@pytest.mark.asyncio
async def test_confirm_appointment_changes_pending_to_confirmed():
    appointment = make_appointment()
    service, repositories = make_service_under_test(appointment)

    confirmed_appointment = make_appointment(AppointmentStatus.CONFIRMED)
    repositories["appointment"].update.return_value = confirmed_appointment

    result = await service.confirm_appointment(
        APPOINTMENT_ID,
        MASTER_ID,
    )

    assert result.status == AppointmentStatus.CONFIRMED
    repositories["master"].get_by_id_for_update.assert_awaited_once_with(MASTER_ID)
    repositories["appointment"].update.assert_awaited_once()


@pytest.mark.asyncio
async def test_complete_appointment_changes_confirmed_to_completed():
    appointment = make_appointment(AppointmentStatus.CONFIRMED)
    service, repositories = make_service_under_test(appointment)

    completed_appointment = make_appointment(AppointmentStatus.COMPLETED)
    repositories["appointment"].update.return_value = completed_appointment

    result = await service.complete_appointment(
        APPOINTMENT_ID,
        MASTER_ID,
    )

    assert result.status == AppointmentStatus.COMPLETED
    repositories["master"].get_by_id_for_update.assert_awaited_once_with(MASTER_ID)
    repositories["appointment"].update.assert_awaited_once()


@pytest.mark.asyncio
async def test_confirm_appointment_rejects_another_masters_appointment():
    appointment = make_appointment()
    service, repositories = make_service_under_test(appointment)

    with pytest.raises(DomainError):
        await service.confirm_appointment(
            APPOINTMENT_ID,
            OTHER_MASTER_ID,
        )

    repositories["master"].get_by_id_for_update.assert_not_awaited()
    repositories["appointment"].update.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_appointment_rejects_pending_appointment():
    appointment = make_appointment(AppointmentStatus.PENDING)
    service, repositories = make_service_under_test(appointment)

    with pytest.raises(InvalidAppointmentStateError):
        await service.complete_appointment(
            APPOINTMENT_ID,
            MASTER_ID,
        )

    repositories["appointment"].update.assert_not_awaited()


@pytest.mark.asyncio
async def test_reschedule_appointment_resets_reminder_timestamp():
    original_appointment = make_appointment(AppointmentStatus.CONFIRMED)

    original_appointment = Appointment(
        id=original_appointment.id,
        client_id=original_appointment.client_id,
        master_id=original_appointment.master_id,
        service_id=original_appointment.service_id,
        starts_at=original_appointment.starts_at,
        ends_at=original_appointment.ends_at,
        status=original_appointment.status,
        price_at_booking=original_appointment.price_at_booking,
        reminder_sent_at=datetime(2026, 11, 29, 9, 0, tzinfo=TZ),
    )

    service, repositories = make_service_under_test(original_appointment)

    service.service_repository.get_active_by_master_id.return_value = [
        Service(
            id=SERVICE_ID,
            name="Haircut",
            category=ServiceCategory.HAIR_ATELIER,
            duration_minutes=60,
            price=500,
        )
    ]

    updated_appointment = Appointment(
        id=APPOINTMENT_ID,
        client_id=CLIENT_ID,
        master_id=MASTER_ID,
        service_id=SERVICE_ID,
        starts_at=datetime(2026, 12, 5, 11, 0, tzinfo=TZ),
        ends_at=datetime(2026, 12, 5, 12, 0, tzinfo=TZ),
        status=AppointmentStatus.CONFIRMED,
        price_at_booking=500,
    )

    repositories["appointment"].update.return_value = updated_appointment

    result = await service.reschedule_appointment(
        appointment_id=APPOINTMENT_ID,
        client_id=CLIENT_ID,
        new_starts_at=datetime(2026, 12, 5, 11, 0, tzinfo=TZ),
    )

    assert result.starts_at == datetime(2026, 12, 5, 11, 0, tzinfo=TZ)
    assert result.ends_at == datetime(2026, 12, 5, 12, 0, tzinfo=TZ)
    assert result.reminder_sent_at is None

    repositories["appointment"].update.assert_awaited_once()
    repositories["reschedule"].create.assert_awaited_once()

    reschedule_record = repositories["reschedule"].create.await_args.args[0]

    assert reschedule_record.appointment_id == APPOINTMENT_ID
    assert reschedule_record.old_starts_at == original_appointment.starts_at
    assert reschedule_record.new_starts_at == datetime(2026, 12, 5, 11, 0, tzinfo=TZ)
