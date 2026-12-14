from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from ..rooms.service import RoomNotFound
from . import repository
from .models import Booking
from .schemas import BookingCreate, BookingFilters, BookingPage, BookingUpdate


CONFIRMATION_TIMEOUT = timedelta(minutes=30)


class BookingNotFound(Exception):
    pass


class RoomOccupied(Exception):
    pass


class InvalidBooking(Exception):
    pass


def validate_dates(check_in: date, check_out: date):
    if check_out <= check_in:
        raise InvalidBooking("Выезд должен быть позже заезда")


def calculate_total(price: Decimal, check_in: date, check_out: date) -> Decimal:
    total = price * (check_out - check_in).days
    if total > Decimal("9999999999.99"):
        raise InvalidBooking("Стоимость проживания превышает допустимую сумму")
    return total


async def available_room(
    session: AsyncSession, room_id: UUID, check_in: date, check_out: date,
    exclude_id: UUID | None = None,
):
    validate_dates(check_in, check_out)
    room = await repository.lock_room(session, room_id)
    if room is None:
        raise RoomNotFound()
    if await repository.is_occupied(session, room_id, check_in, check_out, exclude_id):
        raise RoomOccupied()
    return room


async def create(session: AsyncSession, user_id: UUID, data: BookingCreate) -> Booking:
    room = await available_room(session, data.room_id, data.check_in, data.check_out)
    booking = Booking(
        user_id=user_id,
        expires_at=datetime.now(UTC) + CONFIRMATION_TIMEOUT,
        room=room,
        check_in=data.check_in,
        check_out=data.check_out,
        total_price=calculate_total(room.price, data.check_in, data.check_out),
    )
    repository.add(session, booking)
    await session.commit()
    return booking


async def get_owned(
    session: AsyncSession, user_id: UUID, booking_id: UUID, lock: bool = False
) -> Booking:
    booking = await repository.get_owned(session, user_id, booking_id, lock)
    if booking is None or (booking.expires_at and booking.expires_at <= datetime.now(UTC)):
        raise BookingNotFound()
    return booking


async def list_owned(session: AsyncSession, user_id: UUID, filters: BookingFilters) -> BookingPage:
    if filters.check_in and filters.check_out:
        validate_dates(filters.check_in, filters.check_out)
    items, total = await repository.list_owned(session, user_id, filters)
    return BookingPage(items=items, total=total, page=filters.page, limit=filters.limit)


async def update(
    session: AsyncSession, user_id: UUID, booking_id: UUID, data: BookingUpdate
) -> Booking:
    booking = await get_owned(session, user_id, booking_id, lock=True)
    changes = data.model_dump(exclude_unset=True)
    if not changes or None in changes.values():
        raise InvalidBooking("Укажите дату заезда или выезда без пустых значений")
    check_in = data.check_in or booking.check_in
    check_out = data.check_out or booking.check_out
    if (check_in, check_out) == (booking.check_in, booking.check_out):
        return booking

    room = await available_room(session, booking.room_id, check_in, check_out, booking.id)
    booking.total_price = calculate_total(room.price, check_in, check_out)
    booking.check_in = check_in
    booking.check_out = check_out
    booking.is_confirmed = False
    booking.expires_at = datetime.now(UTC) + CONFIRMATION_TIMEOUT
    booking.notification = None
    await session.commit()
    return booking


async def confirm(session: AsyncSession, user_id: UUID, booking_id: UUID) -> Booking:
    booking = await get_owned(session, user_id, booking_id, lock=True)
    if not booking.is_confirmed:
        await available_room(session, booking.room_id, booking.check_in, booking.check_out)
        # Ожидание блокировки номера могло занять остаток срока подтверждения.
        if booking.expires_at and booking.expires_at <= datetime.now(UTC):
            raise BookingNotFound()
        booking.is_confirmed = True
        booking.expires_at = None
        await session.commit()
    return booking


async def delete(session: AsyncSession, user_id: UUID, booking_id: UUID):
    booking = await get_owned(session, user_id, booking_id, lock=True)
    await repository.delete(session, booking)
    await session.commit()
