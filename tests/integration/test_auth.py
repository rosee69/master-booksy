from collections.abc import AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.adapters.security import hash_password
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


@pytest.mark.asyncio
async def test_login_returns_access_token(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    email = "client@example.com"
    password = "test-password"

    user = User(
        id=uuid4(),
        email=email,
        password_hash=hash_password(password),
        role=UserRole.CLIENT,
    )

    await UserRepository(db_session).create(user)

    response = await api_client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


@pytest.mark.asyncio
async def test_login_rejects_incorrect_password(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    email = "client@example.com"

    user = User(
        id=uuid4(),
        email=email,
        password_hash=hash_password("correct-password"),
        role=UserRole.CLIENT,
    )

    await UserRepository(db_session).create(user)

    response = await api_client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."


@pytest.mark.asyncio
async def test_login_rejects_inactive_user(
    db_session: AsyncSession,
    api_client: AsyncClient,
):
    email = "inactive@example.com"

    user = User(
        id=uuid4(),
        email=email,
        password_hash=hash_password("test-password"),
        role=UserRole.CLIENT,
        is_active=False,
    )

    await UserRepository(db_session).create(user)

    response = await api_client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "test-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."
