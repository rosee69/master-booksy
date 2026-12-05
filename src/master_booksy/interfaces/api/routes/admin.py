from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from master_booksy.config import settings
from master_booksy.domain.exceptions import (
    EmailAlreadyRegisteredError,
    MasterNotFoundError,
    ScheduleAlreadyExistsError,
    ServiceAlreadyExistsError,
    ServiceNotFoundError,
)
from master_booksy.interfaces.api.dependencies.auth import CurrentAdmin
from master_booksy.interfaces.api.dependencies.services import get_admin_service
from master_booksy.interfaces.api.schemas.admin import (
    MasterCreate,
    MasterResponse,
    ScheduleCreate,
    ScheduleResponse,
    ScheduleUpdate,
    ServiceCreate,
    ServiceResponse,
    ServiceUpdate,
    TimeOffCreate,
    TimeOffResponse,
    TimeOffUpdate,
)
from master_booksy.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post(
    "/masters",
    response_model=MasterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_master(
    data: MasterCreate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> MasterResponse:
    try:
        master = await service.create_master(
            email=data.email,
            password=data.password,
            display_name=data.display_name,
            bio=data.bio,
        )
        return MasterResponse.model_validate(master)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/services", response_model=list[ServiceResponse])
async def get_services(
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> list[ServiceResponse]:
    services = await service.get_services()
    return [ServiceResponse.model_validate(item) for item in services]


@router.post(
    "/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_service(
    data: ServiceCreate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> ServiceResponse:
    try:
        item = await service.create_service(
            name=data.name,
            category=data.category,
            duration_minutes=data.duration_minutes,
            price=data.price,
            description=data.description,
        )
        return ServiceResponse.model_validate(item)
    except ServiceAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.put("/services/{service_id}", response_model=ServiceResponse)
async def update_service(
    service_id: UUID,
    data: ServiceUpdate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> ServiceResponse:
    try:
        item = await service.update_service(
            service_id=service_id,
            name=data.name,
            category=data.category,
            duration_minutes=data.duration_minutes,
            price=data.price,
            description=data.description,
        )
        return ServiceResponse.model_validate(item)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete(
    "/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def deactivate_service(
    service_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> None:
    try:
        await service.deactivate_service(service_id)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/masters/{master_id}/schedules",
    response_model=list[ScheduleResponse],
)
async def get_master_schedules(
    master_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> list[ScheduleResponse]:
    schedules = await service.get_master_schedules(master_id)
    return [ScheduleResponse.model_validate(item) for item in schedules]


@router.post(
    "/schedules",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_schedule(
    data: ScheduleCreate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> ScheduleResponse:
    try:
        schedule = await service.create_schedule(
            master_id=data.master_id,
            weekday=data.weekday,
            opens_at=data.opens_at,
            closes_at=data.closes_at,
        )
        return ScheduleResponse.model_validate(schedule)
    except ScheduleAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except MasterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.put("/schedules/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: UUID,
    data: ScheduleUpdate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> ScheduleResponse:
    try:
        schedule = await service.update_schedule(
            schedule_id=schedule_id,
            master_id=data.master_id,
            weekday=data.weekday,
            opens_at=data.opens_at,
            closes_at=data.closes_at,
        )
        return ScheduleResponse.model_validate(schedule)
    except ScheduleAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except MasterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete(
    "/schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_schedule(
    schedule_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> None:
    try:
        await service.delete_schedule(schedule_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/masters/{master_id}/time-offs",
    response_model=list[TimeOffResponse],
)
async def get_master_time_offs(
    master_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> list[TimeOffResponse]:
    items = await service.get_master_time_offs(master_id)
    return [TimeOffResponse.model_validate(item) for item in items]


@router.post(
    "/masters/{master_id}/time-offs/import-ical",
    response_model=list[TimeOffResponse],
    status_code=status.HTTP_201_CREATED,
)
async def import_master_time_offs(
    master_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
    file: Annotated[UploadFile, File()],
) -> list[TimeOffResponse]:
    if not file.filename or not file.filename.lower().endswith(".ics"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only .ics files are supported.",
        )

    content = await file.read()

    try:
        items = await service.import_ical(
            master_id=master_id,
            content=content,
            timezone=settings.timezone,
        )
        return [TimeOffResponse.model_validate(item) for item in items]
    except MasterNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.post(
    "/time-offs",
    response_model=TimeOffResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_time_off(
    data: TimeOffCreate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> TimeOffResponse:
    try:
        item = await service.create_time_off(
            master_id=data.master_id,
            starts_at=data.starts_at,
            ends_at=data.ends_at,
            reason=data.reason,
        )
        return TimeOffResponse.model_validate(item)
    except MasterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.put(
    "/time-offs/{time_off_id}",
    response_model=TimeOffResponse,
)
async def update_time_off(
    time_off_id: UUID,
    data: TimeOffUpdate,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> TimeOffResponse:
    try:
        item = await service.update_time_off(
            time_off_id=time_off_id,
            master_id=data.master_id,
            starts_at=data.starts_at,
            ends_at=data.ends_at,
            reason=data.reason,
        )
        return TimeOffResponse.model_validate(item)
    except MasterNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete(
    "/time-offs/{time_off_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_time_off(
    time_off_id: UUID,
    _: CurrentAdmin,
    service: Annotated[AdminService, Depends(get_admin_service)],
) -> None:
    try:
        await service.delete_time_off(time_off_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
