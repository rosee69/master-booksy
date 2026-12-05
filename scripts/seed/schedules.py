from scripts.seed.data import SCHEDULES
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.schedule_model import ScheduleModel


async def seed_schedules(
    session: AsyncSession,
    masters: dict[str, MasterModel],
) -> dict[str, list[ScheduleModel]]:
    """Replace existing schedules with the studio seed schedule."""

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

    await session.execute(
        delete(ScheduleModel).where(
            ScheduleModel.master_id.in_(master_ids)
        )
    )

    for schedule_data in SCHEDULES:
        master_email = schedule_data["master_email"]
        master = masters[master_email]

        schedule = ScheduleModel(
            master_id=master.id,
            weekday=schedule_data["weekday"],
            opens_at=schedule_data["opens_at"],
            closes_at=schedule_data["closes_at"],
        )

        session.add(schedule)
        seeded_schedules.setdefault(master_email, []).append(schedule)

    await session.flush()

    return seeded_schedules

