from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.repositories.client_repository import ClientRepository
from master_booksy.adapters.repositories.master_repository import MasterRepository
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.adapters.security import decode_access_token
from master_booksy.domain.entities.client import Client
from master_booksy.domain.entities.master import Master
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.user_role import UserRole
from master_booksy.interfaces.api.dependencies.database import get_db_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    """Get the authenticated user from the access token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")

        if not isinstance(subject, str):
            raise credentials_exception

        user_id = UUID(subject)

    except (ValueError, jwt.InvalidTokenError) as exc:
        raise credentials_exception from exc

    user = await UserRepository(session).get_by_id(user_id)

    if user is None or not user.is_active:
        raise credentials_exception

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: UserRole) -> Callable[..., Awaitable[User]]:
    """Require the authenticated user to have one of the specified roles."""

    async def role_checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

        return user

    return role_checker


CurrentAdmin = Annotated[
    User,
    Depends(require_role(UserRole.ADMIN)),
]


async def get_current_client(
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Client:
    """Get the client profile of the authenticated user."""
    if user.role != UserRole.CLIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only clients can perform this action.",
        )

    client = await ClientRepository(session).get_by_user_id(user.id)

    if client is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Client profile not found.",
        )

    return client


CurrentClient = Annotated[Client, Depends(get_current_client)]


async def get_current_master(
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Master:
    """Get the master profile of the authenticated user."""
    if user.role != UserRole.MASTER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only masters can perform this action.",
        )

    master = await MasterRepository(session).get_by_user_id(user.id)

    if master is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Master profile not found.",
        )

    return master


CurrentMaster = Annotated[Master, Depends(get_current_master)]
