from collections.abc import AsyncGenerator
from datetime import date
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.repositories.master_repository import MasterRepository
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


async def create_test_master(
    db_session: AsyncSession,
    email: str,
) -> Master:
    user = User(
        id=uuid4(),
        email=email,
        password_hash="hashed-password",
        role=UserRole.MASTER,
    )
    await UserRepository(db_session).create(user)

    master = Master(
        id=uuid4(),
        user_id=user.id,
        display_name="Test Master",
    )
    return await MasterRepository(db_session).create(master)


@pytest.mark.asyncio
async def test_master_can_view_own_appointments(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    master = await create_test_master(db_session, "master@example.com")
    user = await UserRepository(db_session).get_by_id(master.user_id)

    assert user is not None

    token = create_access_token(subject=str(user.id))

    response = await api_client.get(
        f"/api/v1/masters/{master.id}/appointments",
        params={"date": date(2026, 11, 30).isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_master_cannot_view_another_masters_appointments(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    first_master = await create_test_master(
        db_session,
        "first-master@example.com",
    )
    second_master = await create_test_master(
        db_session,
        "second-master@example.com",
    )
    user = await UserRepository(db_session).get_by_id(first_master.user_id)

    assert user is not None

    token = create_access_token(subject=str(user.id))

    response = await api_client.get(
        f"/api/v1/masters/{second_master.id}/appointments",
        params={"date": date(2026, 11, 30).isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_view_master_appointments(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    master = await create_test_master(
        db_session,
        "another-master@example.com",
    )

    response = await api_client.get(
        f"/api/v1/masters/{master.id}/appointments",
        params={"date": date(2026, 11, 30).isoformat()},
    )

    assert response.status_code == 401
