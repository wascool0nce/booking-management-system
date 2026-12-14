from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Query

from booking_management_system.dependencies import CurrentUser, Session

from . import service, tasks
from .schemas import BookingCreate, BookingFilters, BookingPage, BookingResponse, BookingUpdate

router = APIRouter(
    prefix="/bookings",
    tags=["Бронирования"],
    responses={
        401: {"description": "Необходимо войти в систему"},
        422: {"description": "Некорректные данные запроса"},
    },
)

not_found = {"description": "Бронирование не найдено"}
conflict = {"description": "Номер занят на выбранные даты"}


@router.post(
    "",
    summary="Создание бронирования",
    status_code=201,
    response_model=BookingResponse,
    response_description="Бронь создана и ожидает подтверждения",
    responses={404: {"description": "Номер не найден"}, 409: conflict},
)
async def create(data: BookingCreate, session: Session, user: CurrentUser, background: BackgroundTasks):
    """Стоимость рассчитывается по числу ночей. Без подтверждения бронь удаляется через 30 минут."""
    booking = await service.create(session, user.id, data)
    background.add_task(tasks.schedule_cleanup, booking.id, booking.expires_at)
    return booking


@router.get("", summary="Мои бронирования", response_description="Список бронирований")
async def list_bookings(
    session: Session, user: CurrentUser, filters: Annotated[BookingFilters, Query()]
) -> BookingPage:
    """Показывает свои бронирования по дате заезда. Можно выбрать статус и период пересечения."""
    return await service.list_owned(session, user.id, filters)


@router.get(
    "/{id}",
    summary="Детали бронирования",
    response_model=BookingResponse,
    response_description="Бронирование и данные номера",
    responses={404: not_found},
)
async def details(id: UUID, session: Session, user: CurrentUser):
    """Возвращает сведения о бронировании текущего пользователя."""
    return await service.get_owned(session, user.id, id)


@router.patch(
    "/{id}",
    summary="Изменение дат проживания",
    response_model=BookingResponse,
    response_description="Обновлённое бронирование",
    responses={404: not_found, 409: conflict},
)
async def update(
    id: UUID, data: BookingUpdate, session: Session, user: CurrentUser, background: BackgroundTasks
):
    """При смене дат стоимость пересчитывается, а на повторное подтверждение даётся 30 минут."""
    booking = await service.update(session, user.id, id, data)
    if booking.expires_at:
        background.add_task(tasks.schedule_cleanup, booking.id, booking.expires_at)
    return booking


@router.delete(
    "/{id}",
    summary="Удаление бронирования",
    status_code=204,
    response_description="Бронирование удалено",
    responses={404: not_found},
)
async def delete(id: UUID, session: Session, user: CurrentUser):
    """Удаляет свою бронь и освобождает занятые даты."""
    await service.delete(session, user.id, id)


@router.post(
    "/{id}/confirm",
    summary="Подтверждение бронирования",
    response_model=BookingResponse,
    response_description="Бронь подтверждена",
    responses={404: not_found, 409: conflict},
)
async def confirm(id: UUID, session: Session, user: CurrentUser, background: BackgroundTasks):
    """После подтверждения уведомление появится в деталях бронирования."""
    booking = await service.confirm(session, user.id, id)
    if booking.notification is None:
        background.add_task(
            tasks.notify, booking.id, booking.room.title, booking.check_in, booking.check_out
        )
    return booking
