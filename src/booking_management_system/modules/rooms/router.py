from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from booking_management_system.dependencies import OptionalUser, Session

from . import service
from .schemas import RoomFilters, RoomPage, RoomResponse

router = APIRouter(
    prefix="/rooms",
    tags=["Номера"],
    responses={422: {"description": "Некорректные параметры запроса"}},
)


@router.get("", summary="Поиск номеров", response_description="Найденные номера")
async def search(session: Session, filters: Annotated[RoomFilters, Query()]) -> RoomPage:
    """Без дат показывает каталог по возрастанию цены. Для поиска свободных номеров укажите обе даты."""
    try:
        return await service.search(session, filters)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.get(
    "/{id}",
    summary="Информация о номере",
    response_description="Данные номера",
    response_model=RoomResponse,
    responses={404: {"description": "Номер не найден"}, 401: {"description": "Неверный токен"}},
)
async def details(id: UUID, session: Session, user: OptionalUser):
    """Доступно без входа. Для авторизованного пользователя сохраняется просмотр."""
    return await service.get_room(session, id, user)
