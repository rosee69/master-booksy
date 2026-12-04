from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore[import-untyped]
from fastapi import FastAPI

from master_booksy.adapters.database.connection import (
    AsyncSessionFactory,
    dispose_engine,
)
from master_booksy.adapters.database.unit_of_work import SqlAlchemyUnitOfWork
from master_booksy.adapters.notifications.email_sender import SmtpEmailSender
from master_booksy.adapters.repositories.appointment_repository import (
    AppointmentRepository,
)
from master_booksy.adapters.repositories.client_repository import ClientRepository
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.config import settings
from master_booksy.interfaces.api.routes.admin import router as admin_router
from master_booksy.interfaces.api.routes.analytics import router as analytics_router
from master_booksy.interfaces.api.routes.appointments import router as appointments_router
from master_booksy.interfaces.api.routes.auth import router as auth_router
from master_booksy.interfaces.api.routes.masters import router as masters_router
from master_booksy.interfaces.api.routes.slots import router as slots_router
from master_booksy.services.reminder_service import ReminderService


async def send_appointment_reminders() -> None:
    """Find upcoming appointments and send email reminders."""

    async with AsyncSessionFactory() as session:
        reminder_service = ReminderService(
            appointment_repository=AppointmentRepository(session),
            client_repository=ClientRepository(session),
            user_repository=UserRepository(session),
            email_sender=SmtpEmailSender(),
            unit_of_work=SqlAlchemyUnitOfWork(session),
            timezone=settings.timezone,
        )

        await reminder_service.send_due_reminders()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown."""

    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    scheduler.add_job(
        send_appointment_reminders,
        trigger="interval",
        minutes=5,
        id="appointment_reminders",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.now(scheduler.timezone),
    )

    scheduler.start()

    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        await dispose_engine()


app = FastAPI(
    title="Master Booksy API",
    description="REST API for the Arun beauty salon appointment booking system.",
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(appointments_router, prefix="/api/v1")
app.include_router(slots_router, prefix="/api/v1")
app.include_router(masters_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Check application health."""
    return {"status": "ok"}
