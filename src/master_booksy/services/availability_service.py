from datetime import date, datetime, time, timedelta
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.schedule import Schedule
from master_booksy.domain.entities.service import Service
from master_booksy.domain.entities.time_off import TimeOff
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.exceptions import (
    AppointmentInPastError,
    MasterServiceMismatchError,
    OutsideWorkingHoursError,
    ScheduleExceptionError,
    SlotUnavailableError,
)


class MasterReader(Protocol):
    async def get_by_id(self, master_id: UUID) -> Master | None: ...


class ServiceReader(Protocol):
    async def get_active_by_master_id(self, master_id: UUID) -> list[Service]: ...


class ScheduleReader(Protocol):
    async def get_by_master_and_weekday(
        self,
        master_id: UUID,
        weekday: int,
    ) -> list[Schedule]: ...


class TimeOffReader(Protocol):
    async def get_by_master_and_period(
        self,
        master_id: UUID,
        starts_at: datetime,
        ends_at: datetime,
    ) -> list[TimeOff]: ...


class AppointmentReader(Protocol):
    async def get_by_master_and_period(
        self,
        master_id: UUID,
        starts_at: datetime,
        ends_at: datetime,
    ) -> list[Appointment]: ...


class AvailabilityService:
    """Service for calculating and validating available appointment slots."""

    def __init__(
        self,
        master_repository: MasterReader,
        service_repository: ServiceReader,
        schedule_repository: ScheduleReader,
        time_off_repository: TimeOffReader,
        appointment_repository: AppointmentReader,
        timezone: str = "Asia/Bangkok",
        slot_interval_minutes: int = 15,
    ) -> None:
        if slot_interval_minutes <= 0:
            raise ValueError("Slot interval must be greater than zero.")

        self.master_repository = master_repository
        self.service_repository = service_repository
        self.schedule_repository = schedule_repository
        self.time_off_repository = time_off_repository
        self.appointment_repository = appointment_repository
        self.timezone = ZoneInfo(timezone)
        self.slot_interval_minutes = slot_interval_minutes

    async def get_available_slots(
        self,
        master_id: UUID,
        service_id: UUID,
        target_date: date,
        exclude_appointment_id: UUID | None = None,
    ) -> list[datetime]:
        """Return all available appointment start times for a given date."""

        master = await self.master_repository.get_by_id(master_id)

        if master is None or not master.is_active:
            return []

        services = await self.service_repository.get_active_by_master_id(master_id)
        service = next((item for item in services if item.id == service_id), None)

        if service is None:
            raise MasterServiceMismatchError("The service is not available for this master.")

        schedules = await self.schedule_repository.get_by_master_and_weekday(
            master_id,
            target_date.weekday(),
        )

        if not schedules:
            return []

        day_start = datetime.combine(target_date, time.min, tzinfo=self.timezone)
        day_end = day_start + timedelta(days=1)

        time_offs = await self.time_off_repository.get_by_master_and_period(
            master_id,
            day_start,
            day_end,
        )

        appointments = await self.appointment_repository.get_by_master_and_period(
            master_id,
            day_start,
            day_end,
        )

        active_appointments = [
            appointment
            for appointment in appointments
            if appointment.status != AppointmentStatus.CANCELLED
            and appointment.id != exclude_appointment_id
        ]

        duration = timedelta(minutes=service.duration_minutes)
        available_slots: list[datetime] = []
        now = datetime.now(self.timezone)

        for schedule in schedules:
            working_start = datetime.combine(
                target_date,
                schedule.opens_at,
                tzinfo=self.timezone,
            )
            working_end = datetime.combine(
                target_date,
                schedule.closes_at,
                tzinfo=self.timezone,
            )

            slot_start = working_start

            while slot_start + duration <= working_end:
                slot_end = slot_start + duration

                has_time_off = any(
                    self._overlaps(
                        slot_start,
                        slot_end,
                        time_off.starts_at.astimezone(self.timezone),
                        time_off.ends_at.astimezone(self.timezone),
                    )
                    for time_off in time_offs
                )

                has_appointment = any(
                    self._overlaps(
                        slot_start,
                        slot_end,
                        appointment.starts_at.astimezone(self.timezone),
                        appointment.ends_at.astimezone(self.timezone),
                    )
                    for appointment in active_appointments
                )

                if (
                    slot_start > now
                    and not has_time_off
                    and not has_appointment
                ):
                    available_slots.append(slot_start)

                slot_start += timedelta(minutes=self.slot_interval_minutes)

        return sorted(set(available_slots))

    async def validate_slot(
        self,
        master_id: UUID,
        service_id: UUID,
        starts_at: datetime,
        exclude_appointment_id: UUID | None = None,
    ) -> None:
        """Validate a requested slot and raise an error for its specific cause."""

        if starts_at.tzinfo is None or starts_at.utcoffset() is None:
            raise ValueError("Appointment start time must be timezone-aware.")

        local_starts_at = starts_at.astimezone(self.timezone)
        target_date = local_starts_at.date()

        if local_starts_at <= datetime.now(self.timezone):
           raise AppointmentInPastError(
               "Cannot create an appointment in the past."
    )

        master = await self.master_repository.get_by_id(master_id)

        if master is None or not master.is_active:
            raise OutsideWorkingHoursError("The master is unavailable.")

        services = await self.service_repository.get_active_by_master_id(master_id)
        service = next((item for item in services if item.id == service_id), None)

        if service is None:
            raise MasterServiceMismatchError("The service is not available for this master.")

        schedules = await self.schedule_repository.get_by_master_and_weekday(
            master_id,
            target_date.weekday(),
        )

        duration = timedelta(minutes=service.duration_minutes)
        slot_end = local_starts_at + duration

        matching_schedule = None

        for schedule in schedules:
            working_start = datetime.combine(
                target_date,
                schedule.opens_at,
                tzinfo=self.timezone,
            )
            working_end = datetime.combine(
                target_date,
                schedule.closes_at,
                tzinfo=self.timezone,
            )

            if working_start <= local_starts_at and slot_end <= working_end:
                elapsed_seconds = (local_starts_at - working_start).total_seconds()
                interval_seconds = self.slot_interval_minutes * 60

                if elapsed_seconds % interval_seconds == 0:
                    matching_schedule = schedule
                    break

        if matching_schedule is None:
            raise OutsideWorkingHoursError(
                "The requested time is not a valid available slot "
                "within the master's working hours."
            )

        day_start = datetime.combine(target_date, time.min, tzinfo=self.timezone)
        day_end = day_start + timedelta(days=1)

        time_offs = await self.time_off_repository.get_by_master_and_period(
            master_id,
            day_start,
            day_end,
        )

        for time_off in time_offs:
            if self._overlaps(
                local_starts_at,
                slot_end,
                time_off.starts_at.astimezone(self.timezone),
                time_off.ends_at.astimezone(self.timezone),
            ):
                raise ScheduleExceptionError(
                    "The requested time overlaps with the master's time off."
                )

        appointments = await self.appointment_repository.get_by_master_and_period(
            master_id,
            day_start,
            day_end,
        )

        for appointment in appointments:
            if appointment.status == AppointmentStatus.CANCELLED:
                continue

            if appointment.id == exclude_appointment_id:
                continue

            if self._overlaps(
                local_starts_at,
                slot_end,
                appointment.starts_at.astimezone(self.timezone),
                appointment.ends_at.astimezone(self.timezone),
            ):
                raise SlotUnavailableError("The requested appointment slot is already occupied.")

    @staticmethod
    def _overlaps(
        first_start: datetime,
        first_end: datetime,
        second_start: datetime,
        second_end: datetime,
    ) -> bool:
        """Check whether two time intervals overlap."""

        return first_start < second_end and first_end > second_start
