from collections.abc import AsyncGenerator
from datetime import date, time, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.master_service_model import master_services
from master_booksy.adapters.repositories.master_repository import MasterRepository
from master_booksy.adapters.repositories.schedule_repository import ScheduleRepository
from master_booksy.adapters.repositories.service_repository import ServiceRepository
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.schedule import Schedule
from master_booksy.domain.entities.service import Service
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.service_category import ServiceCategory
from master_booksy.domain.enums.user_role import UserRole
from master_booksy.interfaces.api.dependencies.database import get_db_session
from master_booksy.interfaces.api.main import app


@pytest_asyncio.fixture
async def api_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db_session

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db_session, None)


@pytest.mark.asyncio
async def test_get_available_slots(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    user = User(
        id=uuid4(),
        email="slots-master@example.com",
        password_hash="hashed-password",
        role=UserRole.MASTER,
    )
    await UserRepository(db_session).create(user)

    master = Master(
        id=uuid4(),
        user_id=user.id,
        display_name="Test Master",
    )
    await MasterRepository(db_session).create(master)

    service = Service(
        id=uuid4(),
        name="Haircut",
        category=ServiceCategory.HAIR_ATELIER,
        duration_minutes=60,
        price=500,
    )
    await ServiceRepository(db_session).create(service)

    await db_session.execute(
        insert(master_services).values(
            master_id=master.id,
            service_id=service.id,
        )
    )

    schedule = Schedule(
        id=uuid4(),
        master_id=master.id,
        weekday=0,
        opens_at=time(9, 0),
        closes_at=time(18, 0),
    )
    await ScheduleRepository(db_session).create(schedule)

    today = date.today()
    days_until_monday = (7 - today.weekday()) % 7 or 7
    target_date = today + timedelta(days=days_until_monday)

    response = await api_client.get(
        "/api/v1/slots",
        params={
            "master": str(master.id),
            "service": str(service.id),
            "date": target_date.isoformat(),
        },
    )

    assert response.status_code == 200

    slots = response.json()

    assert len(slots) == 33
    assert "09:00:00" in slots[0]
    assert "17:00:00" in slots[-1]
