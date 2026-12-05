from scripts.seed.data import SCHEDULES
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.schedule_model import ScheduleModel


async def seed_schedules(
    session: AsyncSession,
    masters: dict[str, MasterModel],
) -> dict[str, list[ScheduleModel]]:
    """Synchronize studio schedules without unnecessary recreation."""

    seeded_schedules: dict[str, list[ScheduleModel]] = {}

    master_ids = [master.id for master in masters.values()]

    if not master_ids:
        return seeded_schedules

    for schedule_data in SCHEDULES:
        if schedule_data["master_email"] not in masters:
            raise ValueError(
                f"Master with email "
                f"{schedule_data['master_email']} was not found."
            )

    result = await session.execute(
        select(ScheduleModel).where(
            ScheduleModel.master_id.in_(master_ids)
        )
    )
    existing_schedules = result.scalars().all()

    desired_schedules = {
        (
            masters[item["master_email"]].id,
            item["weekday"],
            item["opens_at"],
            item["closes_at"],
        )
        for item in SCHEDULES
    }

    existing_keys = set()

    for schedule in existing_schedules:
        key = (
            schedule.master_id,
            schedule.weekday,
            schedule.opens_at,
            schedule.closes_at,
        )

        if key in desired_schedules and key not in existing_keys:
            existing_keys.add(key)
            continue

        await session.delete(schedule)

    for schedule_data in SCHEDULES:
        master_email = schedule_data["master_email"]
        master = masters[master_email]

        key = (
            master.id,
            schedule_data["weekday"],
            schedule_data["opens_at"],
            schedule_data["closes_at"],
        )

        if key in existing_keys:
            continue

        schedule = ScheduleModel(
            master_id=master.id,
            weekday=schedule_data["weekday"],
            opens_at=schedule_data["opens_at"],
            closes_at=schedule_data["closes_at"],
        )

        session.add(schedule)
        existing_keys.add(key)
        seeded_schedules.setdefault(master_email, []).append(schedule)

    await session.flush()

    result = await session.execute(
        select(ScheduleModel).where(
            ScheduleModel.master_id.in_(master_ids)
        )
    )

    for schedule in result.scalars().all():
        master_email = next(
            email
            for email, master in masters.items()
            if master.id == schedule.master_id
        )
        seeded_schedules.setdefault(master_email, []).append(schedule)

    return seeded_schedules
