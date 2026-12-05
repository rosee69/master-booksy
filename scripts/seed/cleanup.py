from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.appointment_model import (
    AppointmentModel,
)
from master_booksy.adapters.database.models.client_model import ClientModel
from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.service_model import ServiceModel
from master_booksy.adapters.database.models.user_model import UserModel

OLD_MASTER_EMAILS = (
    "arun.master@masterbooksy.local",
    "forbidden.master@example.com",
    "new.master@example.com",
    "second.master@example.com",
)

OLD_CLIENT_EMAILS = (
    "demo.client@masterbooksy.local",
    "second.client@masterbooksy.local",
)

OLD_SERVICE_NAMES = (
    "Haircut Demo",
    "Premium Haircut",
)


async def cleanup_demo_data(session: AsyncSession) -> dict[str, int]:
    """Remove explicitly identified legacy demo data."""

    master_result = await session.execute(
        select(MasterModel.id).join(
            UserModel,
            MasterModel.user_id == UserModel.id,
        ).where(UserModel.email.in_(OLD_MASTER_EMAILS))
    )
    master_ids = list(master_result.scalars().all())

    client_result = await session.execute(
        select(ClientModel.id).join(
            UserModel,
            ClientModel.user_id == UserModel.id,
        ).where(UserModel.email.in_(OLD_CLIENT_EMAILS))
    )
    client_ids = list(client_result.scalars().all())

    service_result = await session.execute(
        select(ServiceModel.id).where(
            ServiceModel.name.in_(OLD_SERVICE_NAMES)
        )
    )
    service_ids = list(service_result.scalars().all())

    appointment_result = await session.execute(
        select(AppointmentModel.id).where(
            (AppointmentModel.master_id.in_(master_ids))
            | (AppointmentModel.client_id.in_(client_ids))
            | (AppointmentModel.service_id.in_(service_ids))
        )
    )
    appointment_ids = list(appointment_result.scalars().all())

    if appointment_ids:
        await session.execute(
            delete(AppointmentModel).where(
                AppointmentModel.id.in_(appointment_ids)
            )
        )

    if master_ids:
        await session.execute(
            delete(MasterModel).where(
                MasterModel.id.in_(master_ids)
            )
        )

    if client_ids:
        await session.execute(
            delete(ClientModel).where(
                ClientModel.id.in_(client_ids)
            )
        )

    if service_ids:
        await session.execute(
            delete(ServiceModel).where(
                ServiceModel.id.in_(service_ids)
            )
        )

    user_result = await session.execute(
        select(UserModel.id).where(
            UserModel.email.in_(
                OLD_MASTER_EMAILS + OLD_CLIENT_EMAILS
            )
        )
    )
    user_ids = list(user_result.scalars().all())

    if user_ids:
        await session.execute(
            delete(UserModel).where(
                UserModel.id.in_(user_ids)
            )
        )

    return {
        "masters": len(master_ids),
        "clients": len(client_ids),
        "services": len(service_ids),
        "appointments": len(appointment_ids),
        "users": len(user_ids),
    }
