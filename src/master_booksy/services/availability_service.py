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
from master_booksy.domain.exceptions import MasterServiceMismatchError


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
    """Calculate available appointment slots."""

    def __init__(
        self,
        master_repository: MasterReader,
        service_repository: ServiceReader,
        schedule_repository: ScheduleReader,
        time_off_repository: TimeOffReader,
        appointment_repository: AppointmentReader,
        *,
        timezone: str = "Asia/Bangkok",
        slot_interval_minutes: int = 15,
    ) -> None:
        if slot_interval_minutes <= 0:
            raise ValueError("Slot interval must be positive")

        self.master_repository = master_repository
        self.service_repository = service_repository
        self.schedule_repository = schedule_repository
        self.time_off_repository = time_off_repository
        self.appointment_repository = appointment_repository
        self.timezone = ZoneInfo(timezone)
        self.slot_interval = timedelta(minutes=slot_interval_minutes)

    async def get_available_slots(
        self,
        master_id: UUID,
        service_id: UUID,
        target_date: date,
        exclude_appointment_id: UUID | None = None,
    ) -> list[datetime]:
        master = await self.master_repository.get_by_id(master_id)

        if master is None or not master.is_active:
            return []

        services = await self.service_repository.get_active_by_master_id(master_id)

        service = next(
            (item for item in services if item.id == service_id),
            None,
        )

        if service is None:
            raise MasterServiceMismatchError("Service is unavailable for this master")

        schedules = await self.schedule_repository.get_by_master_and_weekday(
            master_id,
            target_date.weekday(),
        )

        if not schedules:
            return []

        day_start = datetime.combine(
            target_date,
            time.min,
            tzinfo=self.timezone,
        )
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
        available_slots: set[datetime] = set()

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
                        item.starts_at,
                        item.ends_at,
                    )
                    for item in time_offs
                )

                has_appointment = any(
                    self._overlaps(
                        slot_start,
                        slot_end,
                        item.starts_at,
                        item.ends_at,
                    )
                    for item in active_appointments
                )

                if not has_time_off and not has_appointment:
                    available_slots.add(slot_start)

                slot_start += self.slot_interval

        return sorted(available_slots)

    @staticmethod
    def _overlaps(
        first_start: datetime,
        first_end: datetime,
        second_start: datetime,
        second_end: datetime,
    ) -> bool:
        return first_start < second_end and first_end > second_start
