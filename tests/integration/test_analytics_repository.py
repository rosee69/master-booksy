from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from master_booksy.adapters.repositories.analytics_repository import (
    AnalyticsRepository,
)
from master_booksy.adapters.repositories.appointment_repository import (
    AppointmentRepository,
)
from master_booksy.adapters.repositories.appointment_reschedule_repository import (
    AppointmentRescheduleRepository,
)
from master_booksy.adapters.repositories.client_repository import (
    ClientRepository,
)
from master_booksy.adapters.repositories.master_repository import (
    MasterRepository,
)
from master_booksy.adapters.repositories.service_repository import (
    ServiceRepository,
)
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.domain.entities.appointment import Appointment
from master_booksy.domain.entities.appointment_reschedule import (
    AppointmentReschedule,
)
from master_booksy.domain.entities.client import Client
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.service import Service
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.appointment_status import AppointmentStatus
from master_booksy.domain.enums.service_category import ServiceCategory
from master_booksy.domain.enums.user_role import UserRole

BANGKOK_TZ = ZoneInfo("Asia/Bangkok")


async def create_test_data(db_session):
    user_repository = UserRepository(db_session)

    master_user = User(
        id=uuid4(),
        email="analytics-master@example.com",
        password_hash="hashed-password",
        role=UserRole.MASTER,
    )
    client_user = User(
        id=uuid4(),
        email="analytics-client@example.com",
        password_hash="hashed-password",
        role=UserRole.CLIENT,
    )

    await user_repository.create(master_user)
    await user_repository.create(client_user)

    master = await MasterRepository(db_session).create(
        Master(
            id=uuid4(),
            user_id=master_user.id,
            display_name="Analytics Master",
        )
    )

    client = await ClientRepository(db_session).create(
        Client(
            id=uuid4(),
            user_id=client_user.id,
            full_name="Analytics Client",
        )
    )

    service_repository = ServiceRepository(db_session)

    haircut = await service_repository.create(
        Service(
            id=uuid4(),
            name="Haircut",
            category=ServiceCategory.HAIR_ATELIER,
            duration_minutes=60,
            price=1200,
        )
    )

    coloring = await service_repository.create(
        Service(
            id=uuid4(),
            name="Hair Coloring",
            category=ServiceCategory.HAIR_ATELIER,
            duration_minutes=45,
            price=2500,
        )
    )

    return master, client, haircut, coloring


async def create_test_appointment(
    repository,
    master_id,
    client_id,
    service,
    starts_at,
    duration_minutes,
    status,
):
    ends_at = datetime.fromtimestamp(
        starts_at.timestamp() + duration_minutes * 60,
        tz=BANGKOK_TZ,
    )

    return await repository.create(
        Appointment(
            id=uuid4(),
            client_id=client_id,
            master_id=master_id,
            service_id=service.id,
            starts_at=starts_at,
            ends_at=ends_at,
            status=status,
            price_at_booking=service.price,
        )
    )


@pytest.mark.asyncio
async def test_analytics_repository_returns_correct_statistics(db_session):
    appointment_repository = AppointmentRepository(db_session)
    reschedule_repository = AppointmentRescheduleRepository(db_session)
    analytics_repository = AnalyticsRepository(db_session)

    master, client, haircut, coloring = await create_test_data(db_session)

    period_start = datetime(2026, 8, 10, 0, 0, tzinfo=BANGKOK_TZ)
    period_end = datetime(2026, 8, 17, 0, 0, tzinfo=BANGKOK_TZ)

    first_appointment = await create_test_appointment(
        appointment_repository,
        master.id,
        client.id,
        haircut,
        datetime(2026, 8, 10, 10, 0, tzinfo=BANGKOK_TZ),
        60,
        AppointmentStatus.PENDING,
    )

    second_appointment = await create_test_appointment(
        appointment_repository,
        master.id,
        client.id,
        haircut,
        datetime(2026, 8, 11, 10, 0, tzinfo=BANGKOK_TZ),
        90,
        AppointmentStatus.CONFIRMED,
    )

    await create_test_appointment(
        appointment_repository,
        master.id,
        client.id,
        haircut,
        datetime(2026, 8, 12, 10, 0, tzinfo=BANGKOK_TZ),
        60,
        AppointmentStatus.CANCELLED,
    )

    await create_test_appointment(
        appointment_repository,
        master.id,
        client.id,
        coloring,
        datetime(2026, 8, 13, 10, 0, tzinfo=BANGKOK_TZ),
        45,
        AppointmentStatus.COMPLETED,
    )

    reschedule_events = [
        AppointmentReschedule(
            id=uuid4(),
            appointment_id=first_appointment.id,
            old_starts_at=datetime(2026, 8, 10, 10, 0, tzinfo=BANGKOK_TZ),
            new_starts_at=datetime(2026, 8, 10, 11, 0, tzinfo=BANGKOK_TZ),
            rescheduled_at=datetime(2026, 8, 9, 12, 0, tzinfo=BANGKOK_TZ),
        ),
        AppointmentReschedule(
            id=uuid4(),
            appointment_id=first_appointment.id,
            old_starts_at=datetime(2026, 8, 10, 11, 0, tzinfo=BANGKOK_TZ),
            new_starts_at=datetime(2026, 8, 10, 12, 0, tzinfo=BANGKOK_TZ),
            rescheduled_at=datetime(2026, 8, 10, 12, 0, tzinfo=BANGKOK_TZ),
        ),
        AppointmentReschedule(
            id=uuid4(),
            appointment_id=second_appointment.id,
            old_starts_at=datetime(2026, 8, 11, 10, 0, tzinfo=BANGKOK_TZ),
            new_starts_at=datetime(2026, 8, 11, 11, 0, tzinfo=BANGKOK_TZ),
            rescheduled_at=datetime(2026, 8, 11, 12, 0, tzinfo=BANGKOK_TZ),
        ),
    ]

    for event in reschedule_events:
        await reschedule_repository.create(event)

    workload = await analytics_repository.get_weekly_master_workload(
        period_start,
        period_end,
    )

    popular_services = await analytics_repository.get_popular_services(
        period_start,
        period_end,
    )

    appointment_counts = await analytics_repository.get_appointment_counts(
        period_start,
        period_end,
    )

    rescheduled_count = await analytics_repository.get_rescheduled_appointments_count(
        period_start,
        period_end,
    )

    assert workload == [
        {
            "master_id": master.id,
            "appointments_count": 3,
            "workload_minutes": 195,
        }
    ]

    assert popular_services == [
        {
            "service_id": haircut.id,
            "service_name": "Haircut",
            "appointments_count": 2,
        },
        {
            "service_id": coloring.id,
            "service_name": "Hair Coloring",
            "appointments_count": 1,
        },
    ]

    assert appointment_counts == {
        "total": 4,
        "cancelled": 1,
    }

    assert rescheduled_count == 2
