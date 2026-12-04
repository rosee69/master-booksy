from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.unit_of_work import SqlAlchemyUnitOfWork
from master_booksy.adapters.repositories.analytics_repository import (
    AnalyticsRepository,
)
from master_booksy.adapters.repositories.appointment_repository import (
    AppointmentRepository,
)
from master_booksy.adapters.repositories.appointment_reschedule_repository import (
    AppointmentRescheduleRepository,
)
from master_booksy.adapters.repositories.client_repository import ClientRepository
from master_booksy.adapters.repositories.master_repository import MasterRepository
from master_booksy.adapters.repositories.schedule_repository import ScheduleRepository
from master_booksy.adapters.repositories.service_repository import ServiceRepository
from master_booksy.adapters.repositories.time_off_repository import TimeOffRepository
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.config import settings
from master_booksy.interfaces.api.dependencies.database import get_db_session
from master_booksy.services.admin_service import AdminService
from master_booksy.services.analytics_service import AnalyticsService
from master_booksy.services.appointment_service import AppointmentService
from master_booksy.services.availability_service import AvailabilityService


def get_availability_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AvailabilityService:
    """Provide the availability service."""
    return AvailabilityService(
        master_repository=MasterRepository(session),
        service_repository=ServiceRepository(session),
        schedule_repository=ScheduleRepository(session),
        time_off_repository=TimeOffRepository(session),
        appointment_repository=AppointmentRepository(session),
        timezone=settings.timezone,
    )


AvailabilityServiceDep = Annotated[
    AvailabilityService,
    Depends(get_availability_service),
]


def get_appointment_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    availability_service: AvailabilityServiceDep,
) -> AppointmentService:
    """Provide the appointment service."""
    return AppointmentService(
        master_repository=MasterRepository(session),
        client_repository=ClientRepository(session),
        service_repository=ServiceRepository(session),
        appointment_repository=AppointmentRepository(session),
        availability_service=availability_service,
        reschedule_repository=AppointmentRescheduleRepository(session),
        unit_of_work=SqlAlchemyUnitOfWork(session),
        timezone=settings.timezone,
    )


def get_admin_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AdminService:
    """Provide the admin service."""
    return AdminService(
        user_repository=UserRepository(session),
        master_repository=MasterRepository(session),
        service_repository=ServiceRepository(session),
        schedule_repository=ScheduleRepository(session),
        time_off_repository=TimeOffRepository(session),
        unit_of_work=SqlAlchemyUnitOfWork(session),
    )


def get_analytics_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AnalyticsService:
    """Provide the analytics service."""
    return AnalyticsService(
        analytics_repository=AnalyticsRepository(session),
    )


AdminServiceDep = Annotated[
    AdminService,
    Depends(get_admin_service),
]

AnalyticsServiceDep = Annotated[
    AnalyticsService,
    Depends(get_analytics_service),
]
