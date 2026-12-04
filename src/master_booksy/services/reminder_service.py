import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.client import Client
from master_booksy.domain.entities.user import User
from master_booksy.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


class AppointmentRepositoryProtocol(Protocol):
    async def get_appointments_for_reminders(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[Appointment]: ...

    async def update(self, appointment: Appointment) -> Appointment | None: ...


class ClientRepositoryProtocol(Protocol):
    async def get_by_id(self, client_id: UUID) -> Client | None: ...


class UserRepositoryProtocol(Protocol):
    async def get_by_id(self, user_id: UUID) -> User | None: ...


class EmailSenderProtocol(Protocol):
    async def send_reminder(
        self,
        recipient_email: str,
        client_name: str,
        appointment: Appointment,
    ) -> None: ...


class ReminderService:
    """Send email reminders for upcoming appointments."""

    def __init__(
        self,
        appointment_repository: AppointmentRepositoryProtocol,
        client_repository: ClientRepositoryProtocol,
        user_repository: UserRepositoryProtocol,
        email_sender: EmailSenderProtocol,
        unit_of_work: UnitOfWork,
        timezone: str = "Asia/Bangkok",
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.appointment_repository = appointment_repository
        self.client_repository = client_repository
        self.user_repository = user_repository
        self.email_sender = email_sender
        self.unit_of_work = unit_of_work
        self.timezone = ZoneInfo(timezone)
        self.now_provider = now_provider or (lambda: datetime.now(self.timezone))

    async def send_due_reminders(self) -> int:
        """Send reminders for appointments starting within the next 24 hours."""

        now = self.now_provider().astimezone(self.timezone)
        period_end = now + timedelta(hours=24)

        async with self.unit_of_work:
            appointments = await self.appointment_repository.get_appointments_for_reminders(
                period_start=now,
                period_end=period_end,
            )

        sent_count = 0

        for appointment in appointments:
            try:
                async with self.unit_of_work:
                    client = await self.client_repository.get_by_id(appointment.client_id)

                    if client is None:
                        continue

                    user = await self.user_repository.get_by_id(client.user_id)

                    if user is None or not user.is_active:
                        continue

                await self.email_sender.send_reminder(
                    recipient_email=user.email,
                    client_name=client.full_name,
                    appointment=appointment,
                )

                updated_appointment = replace(
                    appointment,
                    reminder_sent_at=now,
                )

                async with self.unit_of_work:
                    result = await self.appointment_repository.update(updated_appointment)

                if result is not None:
                    sent_count += 1
                else:
                    logger.error(
                        "Appointment %s was not found when saving reminder timestamp",
                        appointment.id,
                    )

            except Exception:
                logger.exception(
                    "Failed to send reminder for appointment %s",
                    appointment.id,
                )

        return sent_count
