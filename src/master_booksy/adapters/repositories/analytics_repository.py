from datetime import datetime
from typing import Any

from sqlalchemy import case, distinct, extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.appointment_model import (
    AppointmentModel,
)
from master_booksy.adapters.database.models.appointment_reschedule_model import (
    AppointmentRescheduleModel,
)
from master_booksy.adapters.database.models.service_model import ServiceModel
from master_booksy.adapters.repositories.base import BaseRepository
from master_booksy.domain.enums.appointment_status import AppointmentStatus


class AnalyticsRepository(BaseRepository):
    """Repository for retrieving salon analytics."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_weekly_master_workload(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]:
        """Get appointment count and workload minutes for each master."""
        workload_minutes = func.sum(
            extract(
                "epoch",
                AppointmentModel.ends_at - AppointmentModel.starts_at,
            )
            / 60
        )

        result = await self.session.execute(
            select(
                AppointmentModel.master_id.label("master_id"),
                func.count(AppointmentModel.id).label("appointments_count"),
                workload_minutes.label("workload_minutes"),
            )
            .where(
                AppointmentModel.starts_at >= period_start,
                AppointmentModel.starts_at < period_end,
                AppointmentModel.status != AppointmentStatus.CANCELLED,
            )
            .group_by(AppointmentModel.master_id)
            .order_by(AppointmentModel.master_id)
        )

        return [
            {
                "master_id": row.master_id,
                "appointments_count": row.appointments_count,
                "workload_minutes": int(row.workload_minutes or 0),
            }
            for row in result.all()
        ]

    async def get_popular_services(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]:
        """Get services ranked by appointment count."""
        result = await self.session.execute(
            select(
                ServiceModel.id.label("service_id"),
                ServiceModel.name.label("service_name"),
                func.count(AppointmentModel.id).label("appointments_count"),
            )
            .join(
                AppointmentModel,
                AppointmentModel.service_id == ServiceModel.id,
            )
            .where(
                AppointmentModel.starts_at >= period_start,
                AppointmentModel.starts_at < period_end,
                AppointmentModel.status != AppointmentStatus.CANCELLED,
            )
            .group_by(ServiceModel.id, ServiceModel.name)
            .order_by(func.count(AppointmentModel.id).desc())
        )

        return [
            {
                "service_id": row.service_id,
                "service_name": row.service_name,
                "appointments_count": row.appointments_count,
            }
            for row in result.all()
        ]

    async def get_appointment_counts(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> dict[str, int]:
        """Get total and cancelled appointment counts for a period."""
        result = await self.session.execute(
            select(
                func.count(AppointmentModel.id).label("total"),
                func.count(
                    case(
                        (
                            AppointmentModel.status == AppointmentStatus.CANCELLED,
                            AppointmentModel.id,
                        ),
                    )
                ).label("cancelled"),
            ).where(
                AppointmentModel.starts_at >= period_start,
                AppointmentModel.starts_at < period_end,
            )
        )

        row = result.one()

        return {
            "total": row.total,
            "cancelled": row.cancelled,
        }

    async def get_rescheduled_appointments_count(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> int:
        """Count distinct appointments rescheduled during a period."""
        result = await self.session.execute(
            select(func.count(distinct(AppointmentRescheduleModel.appointment_id))).where(
                AppointmentRescheduleModel.rescheduled_at >= period_start,
                AppointmentRescheduleModel.rescheduled_at < period_end,
            )
        )

        return result.scalar_one()
