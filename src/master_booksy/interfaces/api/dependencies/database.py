from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.connection import get_session


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session to API endpoints."""
    async for session in get_session():
        yield session
