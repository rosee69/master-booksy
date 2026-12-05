from datetime import datetime, time
from typing import Protocol
from uuid import UUID, uuid4

from master_booksy.adapters.security import hash_password
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.schedule import Schedule
from master_booksy.domain.entities.service import Service
from master_booksy.domain.entities.time_off import TimeOff
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.service_category import ServiceCategory
from master_booksy.domain.enums.user_role import UserRole
from master_booksy.domain.exceptions import (
    EmailAlreadyRegisteredError,
    MasterNotFoundError,
    ScheduleAlreadyExistsError,
    ServiceAlreadyExistsError,
    ServiceNotFoundError,
)
from master_booksy.services.ical_service import parse_ical
from master_booksy.services.unit_of_work import UnitOfWork


class UserRepositoryProtocol(Protocol):
    async def exists_by_email(self, email: str) -> bool: ...

    async def create(self, user: User) -> User: ...


class MasterRepositoryProtocol(Protocol):
    async def get_by_id(self, master_id: UUID) -> Master | None: ...

    async def create(self, master: Master) -> Master: ...


class ServiceRepositoryProtocol(Protocol):
    async def get_by_id(self, service_id: UUID) -> Service | None: ...

    async def get_all(self) -> list[Service]: ...

    async def exists_by_name(self, name: str) -> bool: ...

    async def create(self, service: Service) -> Service: ...

    async def update(self, service: Service) -> Service | None: ...

    async def deactivate(self, service_id: UUID) -> Service | None: ...


class ScheduleRepositoryProtocol(Protocol):
    async def get_by_id(self, schedule_id: UUID) -> Schedule | None: ...

    async def get_by_master_id(self, master_id: UUID) -> list[Schedule]: ...

    async def get_by_master_and_weekday(
        self,
        master_id: UUID,
        weekday: int,
    ) -> list[Schedule]: ...

    async def create(self, schedule: Schedule) -> Schedule: ...

    async def update(self, schedule: Schedule) -> Schedule | None: ...

    async def delete(self, schedule_id: UUID) -> bool: ...


class TimeOffRepositoryProtocol(Protocol):
    async def get_by_id(self, time_off_id: UUID) -> TimeOff | None: ...

    async def get_by_master_id(self, master_id: UUID) -> list[TimeOff]: ...

    async def get_by_master_and_period(
        self,
        master_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> list[TimeOff]: ...

    async def create(self, time_off: TimeOff) -> TimeOff: ...

    async def update(self, time_off: TimeOff) -> TimeOff | None: ...

    async def delete(self, time_off_id: UUID) -> bool: ...


class AdminService:
    """Service for administrative operations."""

    def __init__(
        self,
        user_repository: UserRepositoryProtocol,
        master_repository: MasterRepositoryProtocol,
        service_repository: ServiceRepositoryProtocol,
        schedule_repository: ScheduleRepositoryProtocol,
        time_off_repository: TimeOffRepositoryProtocol,
        unit_of_work: UnitOfWork,
    ) -> None:
        self.user_repository = user_repository
        self.master_repository = master_repository
        self.service_repository = service_repository
        self.schedule_repository = schedule_repository
        self.time_off_repository = time_off_repository
        self.unit_of_work = unit_of_work

    async def create_master(
        self,
        email: str,
        password: str,
        display_name: str,
        bio: str | None = None,
    ) -> Master:
        """Create a master account and profile."""

        if await self.user_repository.exists_by_email(email):
            raise EmailAlreadyRegisteredError(
                "A user with this email address already exists."
            )

        async with self.unit_of_work:
            user = User(
                id=uuid4(),
                email=email,
                password_hash=hash_password(password),
                role=UserRole.MASTER,
            )

            await self.user_repository.create(user)

            master = Master(
                id=uuid4(),
                user_id=user.id,
                display_name=display_name,
                bio=bio,
            )

            return await self.master_repository.create(master)

    async def get_services(self) -> list[Service]:
        """Get all salon services."""
        return await self.service_repository.get_all()

    async def create_service(
        self,
        name: str,
        category: ServiceCategory,
        duration_minutes: int,
        price: int,
        description: str | None = None,
    ) -> Service:
        """Create a salon service."""

        if await self.service_repository.exists_by_name(name):
            raise ServiceAlreadyExistsError(
                "A service with this name already exists."
            )

        service = Service(
            id=uuid4(),
            name=name,
            category=category,
            duration_minutes=duration_minutes,
            price=price,
            description=description,
        )

        async with self.unit_of_work:
            return await self.service_repository.create(service)

    async def update_service(
        self,
        service_id: UUID,
        name: str,
        category: ServiceCategory,
        duration_minutes: int,
        price: int,
        description: str | None = None,
    ) -> Service:
        """Update an existing salon service."""

        service = await self.service_repository.get_by_id(service_id)

        if service is None:
            raise ServiceNotFoundError("Service not found.")

        updated_service = Service(
            id=service.id,
            name=name,
            category=category,
            duration_minutes=duration_minutes,
            price=price,
            description=description,
            is_active=service.is_active,
        )

        async with self.unit_of_work:
            result = await self.service_repository.update(updated_service)

            if result is None:
                raise ServiceNotFoundError("Service not found.")

            return result

    async def deactivate_service(self, service_id: UUID) -> Service:
        """Deactivate an existing salon service."""

        async with self.unit_of_work:
            service = await self.service_repository.deactivate(service_id)

            if service is None:
                raise ServiceNotFoundError("Service not found.")

            return service

    async def get_master_schedules(self, master_id: UUID) -> list[Schedule]:
        """Get all working intervals for a master."""
        return await self.schedule_repository.get_by_master_id(master_id)

    async def create_schedule(
        self,
        master_id: UUID,
        weekday: int,
        opens_at: time,
        closes_at: time,
    ) -> Schedule:
        """Create a working interval for an existing master."""

        if await self.master_repository.get_by_id(master_id) is None:
            raise MasterNotFoundError("Master not found.")

        existing_schedules = await self.schedule_repository.get_by_master_and_weekday(
            master_id,
            weekday,
        )

        for existing in existing_schedules:
            if existing.opens_at == opens_at and existing.closes_at == closes_at:
                raise ScheduleAlreadyExistsError(
                    "An identical schedule already exists for this weekday."
                )

        schedule = Schedule(
            id=uuid4(),
            master_id=master_id,
            weekday=weekday,
            opens_at=opens_at,
            closes_at=closes_at,
        )

        async with self.unit_of_work:
            return await self.schedule_repository.create(schedule)

    async def update_schedule(
        self,
        schedule_id: UUID,
        master_id: UUID,
        weekday: int,
        opens_at: time,
        closes_at: time,
    ) -> Schedule:
        """Update a working interval."""

        if await self.master_repository.get_by_id(master_id) is None:
            raise MasterNotFoundError("Master not found.")

        existing_schedules = await self.schedule_repository.get_by_master_and_weekday(
            master_id,
            weekday,
        )

        for existing in existing_schedules:
            if (
                existing.id != schedule_id
                and existing.opens_at == opens_at
                and existing.closes_at == closes_at
            ):
                raise ScheduleAlreadyExistsError(
                    "An identical schedule already exists for this weekday."
                )

        schedule = Schedule(
            id=schedule_id,
            master_id=master_id,
            weekday=weekday,
            opens_at=opens_at,
            closes_at=closes_at,
        )

        async with self.unit_of_work:
            result = await self.schedule_repository.update(schedule)

            if result is None:
                raise ValueError("Schedule not found.")

            return result

    async def delete_schedule(self, schedule_id: UUID) -> None:
        """Delete a working interval."""

        async with self.unit_of_work:
            deleted = await self.schedule_repository.delete(schedule_id)

            if not deleted:
                raise ValueError("Schedule not found.")

    async def get_master_time_offs(self, master_id: UUID) -> list[TimeOff]:
        """Get all unavailable periods for a master."""
        return await self.time_off_repository.get_by_master_id(master_id)

    async def import_ical(
        self,
        master_id: UUID,
        content: bytes,
        timezone: str,
    ) -> list[TimeOff]:
        """Import unavailable periods from an iCalendar file."""

        if await self.master_repository.get_by_id(master_id) is None:
            raise MasterNotFoundError("Master not found.")

        time_offs = parse_ical(
            content=content,
            master_id=master_id,
            timezone=timezone,
        )

        imported: list[TimeOff] = []

        async with self.unit_of_work:
            for time_off in time_offs:
                existing = await self.time_off_repository.get_by_master_and_period(
                    master_id,
                    time_off.starts_at,
                    time_off.ends_at,
                )

                duplicate = any(
                    item.starts_at == time_off.starts_at
                    and item.ends_at == time_off.ends_at
                    for item in existing
                )

                if duplicate:
                    continue

                imported.append(await self.time_off_repository.create(time_off))

        return imported

    async def create_time_off(
        self,
        master_id: UUID,
        starts_at: datetime,
        ends_at: datetime,
        reason: str | None = None,
    ) -> TimeOff:
        """Create an unavailable period for an existing master."""

        if await self.master_repository.get_by_id(master_id) is None:
            raise MasterNotFoundError("Master not found.")

        time_off = TimeOff(
            id=uuid4(),
            master_id=master_id,
            starts_at=starts_at,
            ends_at=ends_at,
            reason=reason,
        )

        async with self.unit_of_work:
            return await self.time_off_repository.create(time_off)

    async def update_time_off(
        self,
        time_off_id: UUID,
        master_id: UUID,
        starts_at: datetime,
        ends_at: datetime,
        reason: str | None = None,
    ) -> TimeOff:
        """Update an unavailable period."""

        if await self.master_repository.get_by_id(master_id) is None:
            raise MasterNotFoundError("Master not found.")

        time_off = TimeOff(
            id=time_off_id,
            master_id=master_id,
            starts_at=starts_at,
            ends_at=ends_at,
            reason=reason,
        )

        async with self.unit_of_work:
            result = await self.time_off_repository.update(time_off)

            if result is None:
                raise ValueError("Time off not found.")

            return result

    async def delete_time_off(self, time_off_id: UUID) -> None:
        """Delete an unavailable period."""

        async with self.unit_of_work:
            deleted = await self.time_off_repository.delete(time_off_id)

            if not deleted:
                raise ValueError("Time off not found.")
