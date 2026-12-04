from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.repositories.master_repository import MasterRepository
from master_booksy.adapters.repositories.time_off_repository import TimeOffRepository
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.adapters.security import create_access_token
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.user import User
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


async def create_admin(
    db_session: AsyncSession,
) -> tuple[User, str]:
    admin = User(
        id=uuid4(),
        email="admin-ical@example.com",
        password_hash="hashed-password",
        role=UserRole.ADMIN,
    )
    await UserRepository(db_session).create(admin)

    return admin, create_access_token(subject=str(admin.id))


async def create_master(db_session: AsyncSession) -> Master:
    user = User(
        id=uuid4(),
        email="master-ical@example.com",
        password_hash="hashed-password",
        role=UserRole.MASTER,
    )
    await UserRepository(db_session).create(user)

    master = Master(
        id=uuid4(),
        user_id=user.id,
        display_name="iCal Test Master",
    )
    return await MasterRepository(db_session).create(master)


@pytest.mark.asyncio
async def test_admin_can_import_ical(
    db_session: AsyncSession,
    api_client: AsyncClient,
) -> None:
    _, token = await create_admin(db_session)
    master = await create_master(db_session)

    content = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20261201T030000Z
DTEND:20261201T050000Z
SUMMARY:Personal appointment
END:VEVENT
END:VCALENDAR
"""

    response = await api_client.post(
        f"/api/v1/admin/masters/{master.id}/time-offs/import-ical",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("calendar.ics", content, "text/calendar")},
    )

    assert response.status_code == 201
    assert len(response.json()) == 1

    time_offs = await TimeOffRepository(db_session).get_by_master_id(master.id)
    assert len(time_offs) == 1
    assert time_offs[0].reason == "Personal appointment"


@pytest.mark.asyncio
async def test_reimporting_ical_does_not_create_duplicates(
    db_session: AsyncSession,
    api_client: AsyncClient,
) -> None:
    _, token = await create_admin(db_session)
    master = await create_master(db_session)

    content = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
DTSTART:20261201T030000Z
DTEND:20261201T050000Z
SUMMARY:Personal appointment
END:VEVENT
END:VCALENDAR
"""

    url = f"/api/v1/admin/masters/{master.id}/time-offs/import-ical"
    headers = {"Authorization": f"Bearer {token}"}

    first_response = await api_client.post(
        url,
        headers=headers,
        files={"file": ("calendar.ics", content, "text/calendar")},
    )
    second_response = await api_client.post(
        url,
        headers=headers,
        files={"file": ("calendar.ics", content, "text/calendar")},
    )

    assert first_response.status_code == 201
    assert len(first_response.json()) == 1

    assert second_response.status_code == 201
    assert second_response.json() == []

    time_offs = await TimeOffRepository(db_session).get_by_master_id(master.id)
    assert len(time_offs) == 1


@pytest.mark.asyncio
async def test_non_admin_cannot_import_ical(
    db_session: AsyncSession,
    api_client: AsyncClient,
) -> None:
    master = await create_master(db_session)

    client_user = User(
        id=uuid4(),
        email="client-ical@example.com",
        password_hash="hashed-password",
        role=UserRole.CLIENT,
    )
    await UserRepository(db_session).create(client_user)

    token = create_access_token(subject=str(client_user.id))

    response = await api_client.post(
        f"/api/v1/admin/masters/{master.id}/time-offs/import-ical",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("calendar.ics", b"BEGIN:VCALENDAR", "text/calendar")},
    )

    assert response.status_code == 403
