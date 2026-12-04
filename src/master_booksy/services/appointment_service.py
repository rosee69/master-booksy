from datetime import date, datetime, time, timedelta
from typing import Protocol
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.appointment_reschedule import (
    AppointmentReschedule,
)
from master_booksy.domain.entities.client import Client
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.service import Service
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.exceptions import (
    DomainError,
    InvalidAppointmentStateError,
    MasterServiceMismatchError,
)
from master_booksy.services.availability_service import AvailabilityService
from master_booksy.services.unit_of_work import UnitOfWork


class MasterRepositoryProtocol(Protocol):
    async def get_by_id_for_update(self, master_id: UUID) -> Master | None: ...


class ClientRepositoryProtocol(Protocol):
    async def get_by_id(self, client_id: UUID) -> Client | None: ...


class ServiceRepositoryProtocol(Protocol):
    async def get_active_by_master_id(
        self,
        master_id: UUID,
    ) -> list[Service]: ...


class AppointmentRepositoryProtocol(Protocol):
    async def get_by_id(self, appointment_id: UUID) -> Appointment | None: ...

    async def get_by_master_and_period(
        self,
        master_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> list[Appointment]: ...

    async def get_by_client_id(
        self,
        client_id: UUID,
        period_start: datetime | None = None,
        period_end: datetime | None = None,
        status: AppointmentStatus | None = None,
    ) -> list[Appointment]: ...

    async def create(self, appointment: Appointment) -> Appointment: ...

    async def update(self, appointment: Appointment) -> Appointment | None: ...


class AppointmentRescheduleRepositoryProtocol(Protocol):
    async def create(
        self,
        reschedule: AppointmentReschedule,
    ) -> AppointmentReschedule: ...


class AppointmentService:
    """Service for managing appointments."""

    def __init__(
        self,
        master_repository: MasterRepositoryProtocol,
        client_repository: ClientRepositoryProtocol,
        service_repository: ServiceRepositoryProtocol,
        appointment_repository: AppointmentRepositoryProtocol,
        availability_service: AvailabilityService,
        reschedule_repository: "AppointmentRescheduleRepositoryProtocol",
        unit_of_work: UnitOfWork,
        timezone: str = "Asia/Bangkok",
    ) -> None:
        self.master_repository = master_repository
        self.client_repository = client_repository
        self.service_repository = service_repository
        self.appointment_repository = appointment_repository
        self.availability_service = availability_service
        self.reschedule_repository = reschedule_repository
        self.unit_of_work = unit_of_work
        self.timezone = ZoneInfo(timezone)

    async def get_client_appointments(
        self,
        client_id: UUID,
        date_from: date | None = None,
        date_to: date | None = None,
        status: AppointmentStatus | None = None,
    ) -> list[Appointment]:
        """Get a client's appointments with optional date and status filters."""

        if date_from is not None and date_to is not None and date_from > date_to:
            raise ValueError("The start date cannot be later than the end date.")

        period_start = (
            datetime.combine(date_from, time.min, tzinfo=self.timezone)
            if date_from is not None
            else None
        )

        period_end = (
            datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=self.timezone)
            if date_to is not None
            else None
        )

        return await self.appointment_repository.get_by_client_id(
            client_id=client_id,
            period_start=period_start,
            period_end=period_end,
            status=status,
        )

    async def get_master_appointments(
        self,
        master_id: UUID,
        target_date: date,
    ) -> list[Appointment]:
        """Get a master's appointments for a specific date."""

        period_start = datetime.combine(
            target_date,
            time.min,
            tzinfo=self.timezone,
        )
        period_end = period_start + timedelta(days=1)

        return await self.appointment_repository.get_by_master_and_period(
            master_id=master_id,
            period_start=period_start,
            period_end=period_end,
        )

    async def create_appointment(
        self,
        client_id: UUID,
        master_id: UUID,
        service_id: UUID,
        starts_at: datetime,
    ) -> Appointment:
        """Create an appointment if the requested slot is available."""

        if starts_at.tzinfo is None or starts_at.utcoffset() is None:
            raise ValueError("Appointment start time must be timezone-aware.")

        local_starts_at = starts_at.astimezone(self.timezone)

        async with self.unit_of_work:
            master = await self.master_repository.get_by_id_for_update(master_id)

            if master is None or not master.is_active:
                raise DomainError("Master does not exist or is inactive.")

            client = await self.client_repository.get_by_id(client_id)

            if client is None:
                raise DomainError("Client does not exist.")

            services = await self.service_repository.get_active_by_master_id(master_id)

            service = next(
                (item for item in services if item.id == service_id),
                None,
            )

            if service is None:
                raise MasterServiceMismatchError("The service is not available for this master.")

            await self.availability_service.validate_slot(
                master_id=master_id,
                service_id=service_id,
                starts_at=local_starts_at,
            )

            appointment = Appointment(
                id=uuid4(),
                client_id=client_id,
                master_id=master_id,
                service_id=service_id,
                starts_at=local_starts_at,
                ends_at=local_starts_at + timedelta(minutes=service.duration_minutes),
                price_at_booking=service.price,
            )

            return await self.appointment_repository.create(appointment)

    async def cancel_appointment(
        self,
        appointment_id: UUID,
        client_id: UUID,
    ) -> Appointment:
        """Cancel an appointment belonging to the specified client."""

        async with self.unit_of_work:
            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None:
                raise DomainError("Appointment does not exist.")

            if appointment.client_id != client_id:
                raise DomainError("You cannot cancel another client's appointment.")

            master = await self.master_repository.get_by_id_for_update(appointment.master_id)

            if master is None:
                raise DomainError("Master does not exist.")

            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None or appointment.client_id != client_id:
                raise DomainError("Appointment does not exist.")

            if appointment.status not in (
                AppointmentStatus.PENDING,
                AppointmentStatus.CONFIRMED,
            ):
                raise InvalidAppointmentStateError("This appointment cannot be cancelled.")

            cancelled_appointment = Appointment(
                id=appointment.id,
                client_id=appointment.client_id,
                master_id=appointment.master_id,
                service_id=appointment.service_id,
                starts_at=appointment.starts_at,
                ends_at=appointment.ends_at,
                status=AppointmentStatus.CANCELLED,
                price_at_booking=appointment.price_at_booking,
                reminder_sent_at=appointment.reminder_sent_at,
            )

            updated_appointment = await self.appointment_repository.update(cancelled_appointment)

            if updated_appointment is None:
                raise DomainError("Appointment could not be updated.")

            return updated_appointment

    async def reschedule_appointment(
        self,
        appointment_id: UUID,
        client_id: UUID,
        new_starts_at: datetime,
    ) -> Appointment:
        """Reschedule an appointment belonging to the specified client."""

        if new_starts_at.tzinfo is None or new_starts_at.utcoffset() is None:
            raise ValueError("Appointment start time must be timezone-aware.")

        local_starts_at = new_starts_at.astimezone(self.timezone)

        async with self.unit_of_work:
            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None:
                raise DomainError("Appointment does not exist.")

            if appointment.client_id != client_id:
                raise DomainError("You cannot reschedule another client's appointment.")

            master = await self.master_repository.get_by_id_for_update(appointment.master_id)

            if master is None or not master.is_active:
                raise DomainError("Master does not exist or is inactive.")

            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None or appointment.client_id != client_id:
                raise DomainError("Appointment does not exist.")

            if appointment.status not in (
                AppointmentStatus.PENDING,
                AppointmentStatus.CONFIRMED,
            ):
                raise InvalidAppointmentStateError("This appointment cannot be rescheduled.")

            services = await self.service_repository.get_active_by_master_id(appointment.master_id)

            service = next(
                (item for item in services if item.id == appointment.service_id),
                None,
            )

            if service is None:
                raise MasterServiceMismatchError("The service is not available for this master.")

            await self.availability_service.validate_slot(
                master_id=appointment.master_id,
                service_id=appointment.service_id,
                starts_at=local_starts_at,
                exclude_appointment_id=appointment.id,
            )

            if appointment.starts_at == local_starts_at:
                raise ValueError("New appointment time must differ from the current time.")

            rescheduled_appointment = Appointment(
                id=appointment.id,
                client_id=appointment.client_id,
                master_id=appointment.master_id,
                service_id=appointment.service_id,
                starts_at=local_starts_at,
                ends_at=local_starts_at + timedelta(minutes=service.duration_minutes),
                status=appointment.status,
                price_at_booking=appointment.price_at_booking,
            )

            updated_appointment = await self.appointment_repository.update(rescheduled_appointment)

            if updated_appointment is None:
                raise DomainError("Appointment could not be updated.")

            reschedule = AppointmentReschedule(
                id=uuid4(),
                appointment_id=appointment.id,
                old_starts_at=appointment.starts_at,
                new_starts_at=local_starts_at,
                rescheduled_at=datetime.now(self.timezone),
            )

            await self.reschedule_repository.create(reschedule)

            return updated_appointment

    async def confirm_appointment(
        self,
        appointment_id: UUID,
        master_id: UUID,
    ) -> Appointment:
        """Confirm an appointment belonging to the specified master."""

        async with self.unit_of_work:
            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None:
                raise DomainError("Appointment does not exist.")

            if appointment.master_id != master_id:
                raise DomainError("You cannot confirm another master's appointment.")

            master = await self.master_repository.get_by_id_for_update(master_id)

            if master is None:
                raise DomainError("Master does not exist.")

            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None or appointment.master_id != master_id:
                raise DomainError("Appointment does not exist.")

            if appointment.status != AppointmentStatus.PENDING:
                raise InvalidAppointmentStateError("Only pending appointments can be confirmed.")

            confirmed_appointment = Appointment(
                id=appointment.id,
                client_id=appointment.client_id,
                master_id=appointment.master_id,
                service_id=appointment.service_id,
                starts_at=appointment.starts_at,
                ends_at=appointment.ends_at,
                status=AppointmentStatus.CONFIRMED,
                price_at_booking=appointment.price_at_booking,
                reminder_sent_at=appointment.reminder_sent_at,
            )

            updated_appointment = await self.appointment_repository.update(confirmed_appointment)

            if updated_appointment is None:
                raise DomainError("Appointment could not be updated.")

            return updated_appointment

    async def complete_appointment(
        self,
        appointment_id: UUID,
        master_id: UUID,
    ) -> Appointment:
        """Complete an appointment belonging to the specified master."""

        async with self.unit_of_work:
            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None:
                raise DomainError("Appointment does not exist.")

            if appointment.master_id != master_id:
                raise DomainError("You cannot complete another master's appointment.")

            master = await self.master_repository.get_by_id_for_update(master_id)

            if master is None:
                raise DomainError("Master does not exist.")

            appointment = await self.appointment_repository.get_by_id(appointment_id)

            if appointment is None or appointment.master_id != master_id:
                raise DomainError("Appointment does not exist.")

            if appointment.status != AppointmentStatus.CONFIRMED:
                raise InvalidAppointmentStateError("Only confirmed appointments can be completed.")

            completed_appointment = Appointment(
                id=appointment.id,
                client_id=appointment.client_id,
                master_id=appointment.master_id,
                service_id=appointment.service_id,
                starts_at=appointment.starts_at,
                ends_at=appointment.ends_at,
                status=AppointmentStatus.COMPLETED,
                price_at_booking=appointment.price_at_booking,
                reminder_sent_at=appointment.reminder_sent_at,
            )

            updated_appointment = await self.appointment_repository.update(completed_appointment)

            if updated_appointment is None:
                raise DomainError("Appointment could not be updated.")

            return updated_appointment
