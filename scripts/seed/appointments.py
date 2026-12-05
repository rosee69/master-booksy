from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from scripts.seed.data import MASTERS, SCHEDULES, STUDIO_TIMEZONE
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from master_booksy.adapters.database.models.appointment_model import (
    AppointmentModel,
)
from master_booksy.adapters.database.models.client_model import ClientModel
from master_booksy.adapters.database.models.master_model import MasterModel
from master_booksy.adapters.database.models.service_model import ServiceModel
from master_booksy.domain.enums.appointment_status import AppointmentStatus


async def seed_appointments(
    session: AsyncSession,
    masters: dict[str, MasterModel],
    clients: dict[str, ClientModel],
    services: dict[str, ServiceModel],
) -> list[AppointmentModel]:
    """Create demo appointments without duplicates or time conflicts."""

    timezone = ZoneInfo(STUDIO_TIMEZONE)
    today = datetime.now(timezone).date()

    statuses = [
        AppointmentStatus.COMPLETED,
        AppointmentStatus.COMPLETED,
        AppointmentStatus.COMPLETED,
        AppointmentStatus.COMPLETED,
        AppointmentStatus.COMPLETED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.PENDING,
        AppointmentStatus.PENDING,
        AppointmentStatus.PENDING,
        AppointmentStatus.PENDING,
        AppointmentStatus.PENDING,
    ]

    if not clients:
        raise ValueError("No clients are available for seed appointments.")

    masters_by_category = {
        item["email"]: item["category"]
        for item in MASTERS
    }

    schedules_by_master: dict[str, list[dict]] = {}

    for schedule in SCHEDULES:
        schedules_by_master.setdefault(
            schedule["master_email"], []
        ).append(schedule)

    master_emails = list(masters_by_category)
    client_list = list(clients.values())

    created: list[AppointmentModel] = []

    for index, status in enumerate(statuses):
        master_email = master_emails[index % len(master_emails)]
        master = masters.get(master_email)

        if master is None:
            raise ValueError(f"Master {master_email} was not found.")

        category = masters_by_category[master_email]

        category_services = sorted(
            [
                service
                for service in services.values()
                if service.category == category
            ],
            key=lambda service: service.name,
        )

        if not category_services:
            raise ValueError(
                f"No services found for master {master_email}."
            )

        service = category_services[index % len(category_services)]
        client = client_list[index % len(client_list)]

        is_past = status in (
            AppointmentStatus.COMPLETED,
            AppointmentStatus.CANCELLED,
        )

        date_offsets = (
            range(-1, -31, -1)
            if is_past
            else range(1, 31)
        )

        selected_appointment = None

        for offset in date_offsets:
            target_date = today + timedelta(days=offset)

            matching_schedules = [
                schedule
                for schedule in schedules_by_master.get(master_email, [])
                if schedule["weekday"] == target_date.weekday()
            ]

            if not matching_schedules:
                continue

            day_start = datetime.combine(
                target_date,
                time.min,
                tzinfo=timezone,
            )
            day_end = day_start + timedelta(days=1)

            result = await session.execute(
                select(AppointmentModel).where(
                    AppointmentModel.master_id == master.id,
                    AppointmentModel.starts_at < day_end,
                    AppointmentModel.ends_at > day_start,
                )
            )
            existing_appointments = result.scalars().all()

            duration = timedelta(
                minutes=service.duration_minutes
            )

            for schedule in matching_schedules:
                slot_start = datetime.combine(
                    target_date,
                    schedule["opens_at"],
                    tzinfo=timezone,
                )
                working_end = datetime.combine(
                    target_date,
                    schedule["closes_at"],
                    tzinfo=timezone,
                )

                while slot_start + duration <= working_end:
                    slot_end = slot_start + duration

                    exact_existing = next(
                        (
                            appointment
                            for appointment in existing_appointments
                            if appointment.client_id == client.id
                            and appointment.service_id == service.id
                            and appointment.starts_at == slot_start
                        ),
                        None,
                    )

                    if exact_existing is not None:
                        selected_appointment = exact_existing
                        break

                    has_conflict = any(
                        appointment.status != AppointmentStatus.CANCELLED
                        and slot_start < appointment.ends_at
                        and slot_end > appointment.starts_at
                        for appointment in existing_appointments
                    )

                    if not has_conflict:
                        selected_appointment = AppointmentModel(
                            client_id=client.id,
                            master_id=master.id,
                            service_id=service.id,
                            starts_at=slot_start,
                            ends_at=slot_end,
                            status=status,
                            price_at_booking=service.price,
                        )
                        session.add(selected_appointment)
                        await session.flush()
                        break

                    slot_start += timedelta(minutes=15)

                if selected_appointment is not None:
                    break

            if selected_appointment is not None:
                break

        if selected_appointment is None:
            raise ValueError(
                f"Could not create appointment {index + 1} "
                f"for master {master_email}."
            )

        created.append(selected_appointment)

    return created
