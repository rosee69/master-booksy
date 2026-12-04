from datetime import datetime
from typing import Any, Protocol


class AnalyticsRepositoryProtocol(Protocol):
    async def get_weekly_master_workload(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]: ...

    async def get_popular_services(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]: ...

    async def get_appointment_counts(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> dict[str, int]: ...

    async def get_rescheduled_appointments_count(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> int: ...


class AnalyticsService:
    """Service for generating salon analytics."""

    def __init__(
        self,
        analytics_repository: AnalyticsRepositoryProtocol,
    ) -> None:
        self.analytics_repository = analytics_repository

    @staticmethod
    def _validate_period(
        period_start: datetime,
        period_end: datetime,
    ) -> None:
        if period_start.tzinfo is None or period_start.utcoffset() is None:
            raise ValueError("Period start must be timezone-aware.")

        if period_end.tzinfo is None or period_end.utcoffset() is None:
            raise ValueError("Period end must be timezone-aware.")

        if period_start >= period_end:
            raise ValueError("Period start must be earlier than period end.")

    async def get_weekly_master_workload(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]:
        """Get weekly workload statistics for masters."""
        self._validate_period(period_start, period_end)

        return await self.analytics_repository.get_weekly_master_workload(
            period_start,
            period_end,
        )

    async def get_popular_services(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> list[dict[str, Any]]:
        """Get popular services for a selected period."""
        self._validate_period(period_start, period_end)

        return await self.analytics_repository.get_popular_services(
            period_start,
            period_end,
        )

    async def get_cancellation_statistics(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> dict[str, int | float]:
        """Get appointment cancellation statistics."""
        self._validate_period(period_start, period_end)

        counts = await self.analytics_repository.get_appointment_counts(
            period_start,
            period_end,
        )

        total = counts["total"]
        cancelled = counts["cancelled"]

        cancellation_rate = round(cancelled / total * 100, 2) if total > 0 else 0.0

        return {
            "total_appointments": total,
            "cancelled_appointments": cancelled,
            "cancellation_rate": cancellation_rate,
        }

    async def get_reschedule_statistics(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> dict[str, int | float]:
        """Get appointment rescheduling statistics."""
        self._validate_period(period_start, period_end)

        counts = await self.analytics_repository.get_appointment_counts(
            period_start,
            period_end,
        )

        total = counts["total"]

        rescheduled = await self.analytics_repository.get_rescheduled_appointments_count(
            period_start,
            period_end,
        )

        reschedule_rate = round(rescheduled / total * 100, 2) if total > 0 else 0.0

        return {
            "total_appointments": total,
            "rescheduled_appointments": rescheduled,
            "reschedule_rate": reschedule_rate,
        }
