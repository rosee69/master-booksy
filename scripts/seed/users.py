from scripts.seed.data import CLIENTS, MASTERS, SEED_PASSWORD
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.client_model import ClientModel
from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.user_model import UserModel
from master_booksy.adapters.security import hash_password
from master_booksy.domain.enums.user_role import UserRole


async def seed_users(
    session: AsyncSession,
) -> tuple[dict[str, MasterModel], dict[str, ClientModel]]:
    """Create or synchronize seed users and their profiles."""

    password_hash = hash_password(SEED_PASSWORD)

    masters: dict[str, MasterModel] = {}
    clients: dict[str, ClientModel] = {}

    for master_data in MASTERS:
        email = master_data["email"]

        result = await session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        user = result.scalar_one_or_none()

        if user is None:
            user = UserModel(
                email=email,
                password_hash=password_hash,
                role=UserRole.MASTER,
                is_active=True,
            )
            session.add(user)
            await session.flush()

        elif user.role != UserRole.MASTER:
            raise ValueError(
                f"Email {email} is already registered "
                f"with role {user.role}."
            )

        user.is_active = True

        result = await session.execute(
            select(MasterModel).where(
                MasterModel.user_id == user.id
            )
        )
        master = result.scalar_one_or_none()

        if master is None:
            master = MasterModel(
                user_id=user.id,
                display_name=master_data["display_name"],
                bio=master_data["bio"],
                is_active=True,
            )
            session.add(master)
            await session.flush()
        else:
            master.display_name = master_data["display_name"]
            master.bio = master_data["bio"]
            master.is_active = True

        masters[email] = master

    for client_data in CLIENTS:
        email = client_data["email"]

        result = await session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        user = result.scalar_one_or_none()

        if user is None:
            user = UserModel(
                email=email,
                password_hash=password_hash,
                role=UserRole.CLIENT,
                is_active=True,
            )
            session.add(user)
            await session.flush()

        elif user.role != UserRole.CLIENT:
            raise ValueError(
                f"Email {email} is already registered "
                f"with role {user.role}."
            )

        user.is_active = True

        result = await session.execute(
            select(ClientModel).where(
                ClientModel.user_id == user.id
            )
        )
        client = result.scalar_one_or_none()

        if client is None:
            client = ClientModel(
                user_id=user.id,
                full_name=client_data["full_name"],
                phone=client_data["phone"],
            )
            session.add(client)
            await session.flush()
        else:
            client.full_name = client_data["full_name"]
            client.phone = client_data["phone"]

        clients[email] = client

    return masters, clients
