from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.appointment_reschedule_model import (
    AppointmentRescheduleModel,
)
from master_booksy.adapters.repositories.base import BaseRepository
from master_booksy.domain.entities.appointment_reschedule import (
    AppointmentReschedule,
)


class AppointmentRescheduleRepository(BaseRepository):
    """Repository for managing appointment reschedule history."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def create(
        self,
        reschedule: AppointmentReschedule,
    ) -> AppointmentReschedule:
        """Save an appointment reschedule event."""
        model = AppointmentRescheduleModel(
            id=reschedule.id,
            appointment_id=reschedule.appointment_id,
            old_starts_at=reschedule.old_starts_at,
            new_starts_at=reschedule.new_starts_at,
            rescheduled_at=reschedule.rescheduled_at,
        )

        self.session.add(model)
        await self.session.flush()

        return self._to_entity(model)

    async def get_by_appointment_id(
        self,
        appointment_id: UUID,
    ) -> list[AppointmentReschedule]:
        """Get all reschedule events for an appointment."""
        result = await self.session.execute(
            select(AppointmentRescheduleModel)
            .where(AppointmentRescheduleModel.appointment_id == appointment_id)
            .order_by(AppointmentRescheduleModel.rescheduled_at)
        )
        models = result.scalars().all()

        return [self._to_entity(model) for model in models]

    @staticmethod
    def _to_entity(model: AppointmentRescheduleModel) -> AppointmentReschedule:
        """Convert an ORM model into a domain entity."""
        return AppointmentReschedule(
            id=model.id,
            appointment_id=model.appointment_id,
            old_starts_at=model.old_starts_at,
            new_starts_at=model.new_starts_at,
            rescheduled_at=model.rescheduled_at,
        )
