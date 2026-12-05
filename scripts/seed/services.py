from scripts.seed.data import MASTERS, SERVICES
from sqlalchemy import delete, select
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
    """Create or update studio services and synchronize master assignments."""

    masters_by_category: dict[str, list[MasterModel]] = {}

    for master_data in MASTERS:
        master = masters[master_data["email"]]
        category = master_data["category"]

        masters_by_category.setdefault(category, []).append(master)

    seeded_services: dict[str, ServiceModel] = {}

    # Create or update services and assign matching masters.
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

    # Synchronize existing assignments.
    seeded_service_ids = [
        service.id for service in seeded_services.values()
    ]
    seeded_master_ids = [
        master.id
        for category_masters in masters_by_category.values()
        for master in category_masters
    ]

    desired_pairs = {
        (master.id, seeded_services[service_data["name"]].id)
        for service_data in SERVICES
        for master in masters_by_category.get(
            service_data["category"],
            [],
        )
    }

    if seeded_service_ids and seeded_master_ids:
        result = await session.execute(
            select(
                master_services.c.master_id,
                master_services.c.service_id,
            ).where(
                master_services.c.master_id.in_(seeded_master_ids),
                master_services.c.service_id.in_(seeded_service_ids),
            )
        )

        for master_id, service_id in result.all():
            if (master_id, service_id) not in desired_pairs:
                await session.execute(
                    delete(master_services).where(
                        master_services.c.master_id == master_id,
                        master_services.c.service_id == service_id,
                    )
                )

    return seeded_services
