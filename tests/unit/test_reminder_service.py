from datetime import datetime, timedelta
from types import TracebackType
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.client import Client
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.enums.user_role import UserRole
from master_booksy.services.reminder_service import ReminderService

TZ = ZoneInfo("Asia/Bangkok")
NOW = datetime(2026, 12, 3, 10, 0, tzinfo=TZ)

CLIENT_ID = uuid4()
USER_ID = uuid4()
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
    starts_at: datetime | None = None,
) -> Appointment:
    starts_at = starts_at or NOW + timedelta(hours=23)

    return Appointment(
        id=APPOINTMENT_ID,
        client_id=CLIENT_ID,
        master_id=uuid4(),
        service_id=uuid4(),
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=1),
        status=AppointmentStatus.CONFIRMED,
        price_at_booking=500,
    )


def make_service_under_test(
    appointment: Appointment,
    user_active: bool = True,
) -> tuple[ReminderService, dict[str, AsyncMock]]:
    appointment_repository = AsyncMock()
    client_repository = AsyncMock()
    user_repository = AsyncMock()
    email_sender = AsyncMock()

    client_repository.get_by_id.return_value = Client(
        id=CLIENT_ID,
        user_id=USER_ID,
        full_name="Test Client",
    )

    user_repository.get_by_id.return_value = User(
        id=USER_ID,
        email="client@example.com",
        password_hash="test-hash",
        role=next(iter(UserRole)),
        is_active=user_active,
    )

    appointment_repository.get_appointments_for_reminders.return_value = [appointment]
    appointment_repository.update.return_value = appointment

    service = ReminderService(
        appointment_repository=appointment_repository,
        client_repository=client_repository,
        user_repository=user_repository,
        email_sender=email_sender,
        unit_of_work=FakeUnitOfWork(),
        now_provider=lambda: NOW,
    )

    dependencies = {
        "appointment": appointment_repository,
        "client": client_repository,
        "user": user_repository,
        "email": email_sender,
    }

    return service, dependencies


@pytest.mark.asyncio
async def test_send_due_reminders_sends_email_and_saves_timestamp():
    appointment = make_appointment()
    service, dependencies = make_service_under_test(appointment)

    result = await service.send_due_reminders()

    assert result == 1
    dependencies["email"].send_reminder.assert_awaited_once()
    dependencies["appointment"].update.assert_awaited_once()

    updated_appointment = dependencies["appointment"].update.await_args.args[0]
    assert updated_appointment.reminder_sent_at == NOW

    query = dependencies["appointment"].get_appointments_for_reminders
    assert query.await_args.kwargs == {
        "period_start": NOW,
        "period_end": NOW + timedelta(hours=24),
    }


@pytest.mark.asyncio
async def test_send_due_reminders_skips_inactive_user():
    appointment = make_appointment()
    service, dependencies = make_service_under_test(
        appointment,
        user_active=False,
    )

    result = await service.send_due_reminders()

    assert result == 0
    dependencies["email"].send_reminder.assert_not_awaited()
    dependencies["appointment"].update.assert_not_awaited()


@pytest.mark.asyncio
async def test_send_due_reminders_skips_missing_client():
    appointment = make_appointment()
    service, dependencies = make_service_under_test(appointment)

    dependencies["client"].get_by_id.return_value = None

    result = await service.send_due_reminders()

    assert result == 0
    dependencies["email"].send_reminder.assert_not_awaited()
    dependencies["appointment"].update.assert_not_awaited()


@pytest.mark.asyncio
async def test_send_due_reminders_does_not_mark_failed_email_as_sent():
    appointment = make_appointment()
    service, dependencies = make_service_under_test(appointment)

    dependencies["email"].send_reminder.side_effect = RuntimeError("SMTP connection failed")

    result = await service.send_due_reminders()

    assert result == 0
    dependencies["appointment"].update.assert_not_awaited()


@pytest.mark.asyncio
async def test_send_due_reminders_continues_after_email_failure():
    first_appointment = make_appointment()
    second_appointment = make_appointment(NOW + timedelta(hours=22))

    service, dependencies = make_service_under_test(first_appointment)

    dependencies["appointment"].get_appointments_for_reminders.return_value = [
        first_appointment,
        second_appointment,
    ]
    dependencies["email"].send_reminder.side_effect = [
        RuntimeError("SMTP connection failed"),
        None,
    ]

    result = await service.send_due_reminders()

    assert result == 1
    assert dependencies["email"].send_reminder.await_count == 2
    dependencies["appointment"].update.assert_awaited_once()

    updated_appointment = dependencies["appointment"].update.await_args.args[0]
    assert updated_appointment.id == second_appointment.id
    assert updated_appointment.reminder_sent_at == NOW
