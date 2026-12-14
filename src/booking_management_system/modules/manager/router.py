from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from booking_management_system.dependencies import CurrentUser, Session

from ..bookings.schemas import BookingFilters, ManagerBookingPage
from ..rooms.schemas import RoomCreate, RoomResponse, RoomUpdate
from . import service

router = APIRouter(
    prefix="/manager",
    tags=["Кабинет управляющего"],
    responses={
        401: {"description": "Необходимо войти в систему"},
        403: {"description": "Требуются права управляющего"},
        422: {"description": "Некорректные данные запроса"},
    },
)


@router.get(
    "/rooms",
    summary="Мои номера",
    response_model=list[RoomResponse],
    response_description="Список номеров управляющего",
)
async def list_rooms(session: Session, user: CurrentUser):
    """Показывает только номера текущего управляющего."""
    return await service.list_rooms(session, user)


@router.post(
    "/rooms",
    summary="Добавление номера",
    status_code=201,
    response_model=RoomResponse,
    response_description="Номер добавлен",
)
async def create_room(data: RoomCreate, session: Session, user: CurrentUser):
    """Добавляет номер от имени текущего управляющего. Цена указывается за сутки."""
    return await service.create_room(session, user, data)


@router.patch(
    "/rooms/{id}",
    summary="Изменение номера",
    response_model=RoomResponse,
    response_description="Номер обновлён",
    responses={404: {"description": "Номер не найден"}},
)
async def update_room(id: UUID, data: RoomUpdate, session: Session, user: CurrentUser):
    """Обновляет только переданные поля своего номера."""
    return await service.update_room(session, user, id, data)


@router.delete(
    "/rooms/{id}",
    summary="Удаление номера",
    status_code=204,
    response_description="Номер удалён",
    responses={
        404: {"description": "Номер не найден"},
        409: {"description": "У номера есть бронирования"},
    },
)
async def delete_room(id: UUID, session: Session, user: CurrentUser):
    """Удаляет свой номер, если для него нет бронирований."""
    try:
        await service.delete_room(session, user, id)
    except service.RoomHasBookings as error:
        raise HTTPException(409, "Нельзя удалить номер с бронированиями") from error


@router.get(
    "/bookings",
    summary="Бронирования моих номеров",
    response_description="Список бронирований номеров управляющего",
)
async def list_bookings(
    session: Session, user: CurrentUser, filters: Annotated[BookingFilters, Query()]
) -> ManagerBookingPage:
    """Показывает брони только своих номеров. Можно отобрать их по периоду и статусу."""
    return await service.list_bookings(session, user, filters)
