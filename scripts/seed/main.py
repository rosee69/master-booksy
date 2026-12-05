import asyncio

from scripts.seed.appointments import seed_appointments
from scripts.seed.cleanup import cleanup_demo_data
from scripts.seed.schedules import seed_schedules
from scripts.seed.services import seed_services
from scripts.seed.users import seed_users

from master_booksy.adapters.database.connection import (
    AsyncSessionFactory,
    dispose_engine,
)


async def seed_database() -> None:
    """Clean legacy demo data and populate the ARUN studio."""

    try:
        async with AsyncSessionFactory() as session:
            async with session.begin():
                cleanup = await cleanup_demo_data(session)

                masters, clients = await seed_users(session)

                services = await seed_services(
                    session,
                    masters,
                )

                schedules = await seed_schedules(
                    session,
                    masters,
                )

                appointments = await seed_appointments(
                    session,
                    masters,
                    clients,
                    services,
                )

            print("ARUN seed completed successfully!")
            print("\nLegacy demo data removed:")
            for name, count in cleanup.items():
                print(f"{name.capitalize()}: {count}")

            print("\nARUN data:")
            print(f"Masters: {len(masters)}")
            print(f"Clients: {len(clients)}")
            print(f"Services: {len(services)}")
            print(
                "Schedules: "
                f"{sum(len(items) for items in schedules.values())}"
            )
            print(f"Appointments: {len(appointments)}")

    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(seed_database())