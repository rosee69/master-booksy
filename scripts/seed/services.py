from scripts.seed.data import MASTERS, SERVICES
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.master_service_model import (
    master_services,
)
from master_booksy.adapters.database.models.service_model import ServiceModel


async def seed_services(
    session: AsyncSession,
    masters: dict[str, MasterModel],
) -> dict[str, ServiceModel]:
    """Create or update studio services and assign them to matching masters."""

    masters_by_category: dict = {}

    for master_data in MASTERS:
        master = masters[master_data["email"]]
        category = master_data["category"]

        masters_by_category.setdefault(category, []).append(master)

    seeded_services: dict[str, ServiceModel] = {}

    for service_data in SERVICES:
        result = await session.execute(
            select(ServiceModel).where(
                ServiceModel.name == service_data["name"]
            )
        )
        service = result.scalar_one_or_none()

        if service is None:
            service = ServiceModel(**service_data)
            session.add(service)
        else:
            service.category = service_data["category"]
            service.description = service_data.get("description")
            service.duration_minutes = service_data["duration_minutes"]
            service.price = service_data["price"]
            service.is_active = True

        await session.flush()

        seeded_services[service.name] = service

        matching_masters = masters_by_category.get(
            service_data["category"],
            [],
        )

        for master in matching_masters:
            statement = (
                pg_insert(master_services)
                .values(
                    master_id=master.id,
                    service_id=service.id,
                )
                .on_conflict_do_nothing(
                    index_elements=["master_id", "service_id"]
                )
            )
            await session.execute(statement)

    return seeded_services
