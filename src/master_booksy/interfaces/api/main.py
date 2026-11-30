from fastapi import FastAPI

from master_booksy.config import settings
from master_booksy.interfaces.api.routes.admin import router as admin_router
from master_booksy.interfaces.api.routes.appointments import router as appointments_router
from master_booksy.interfaces.api.routes.auth import router as auth_router
from master_booksy.interfaces.api.routes.masters import router as masters_router
from master_booksy.interfaces.api.routes.slots import router as slots_router

app = FastAPI(
    title="Master Booksy API",
    description="REST API for the Arun beauty salon appointment booking system.",
    version="1.0.0",
    debug=settings.debug,
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(appointments_router, prefix="/api/v1")
app.include_router(slots_router, prefix="/api/v1")
app.include_router(masters_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Check application health."""
    return {"status": "ok"}
