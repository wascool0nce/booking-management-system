from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import delete as sql_delete
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..rooms.models import Room
from .models import Booking
from .schemas import BookingFilters


def occupied(room_id, check_in: date, check_out: date, exclude_id: UUID | None = None):
    # День выезда не входит в период проживания.
    query = select(Booking.id).where(
        Booking.room_id == room_id,
        Booking.is_confirmed.is_(True),
        Booking.check_in < check_out,
        Booking.check_out > check_in,
    )
    if exclude_id is not None:
        query = query.where(Booking.id != exclude_id)
    return query.exists()


async def lock_room(session: AsyncSession, room_id: UUID) -> Room | None:
    # Два подтверждения одного номера должны проверять доступность по очереди.
    query = select(Room).where(Room.id == room_id).with_for_update()
    return await session.scalar(query.execution_options(populate_existing=True))


async def is_occupied(
    session: AsyncSession, room_id: UUID, check_in: date, check_out: date,
    exclude_id: UUID | None = None,
) -> bool:
    return await session.scalar(select(occupied(room_id, check_in, check_out, exclude_id)))


async def get_owned(
    session: AsyncSession, user_id: UUID, booking_id: UUID, lock: bool = False
) -> Booking | None:
    query = select(Booking).where(Booking.id == booking_id, Booking.user_id == user_id)
    if lock:
        query = query.with_for_update()
    return await session.scalar(query)


async def list_owned(session: AsyncSession, user_id: UUID, filters: BookingFilters):
    query = select(Booking).where(Booking.user_id == user_id)
    return await booking_page(session, query, filters)


async def list_by_manager(session: AsyncSession, manager_id: UUID, filters: BookingFilters):
    query = select(Booking).join(Booking.room).where(Room.manager_id == manager_id)
    return await booking_page(session, query, filters)


async def booking_page(session: AsyncSession, query, filters: BookingFilters):
    query = query.where(Booking.is_confirmed | (Booking.expires_at > datetime.now(UTC)))
    if filters.is_confirmed is not None:
        query = query.where(Booking.is_confirmed == filters.is_confirmed)
    if filters.check_in:
        query = query.where(Booking.check_out > filters.check_in)
    if filters.check_out:
        query = query.where(Booking.check_in < filters.check_out)

    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    offset = (filters.page - 1) * filters.limit
    query = query.order_by(Booking.check_in, Booking.id).offset(offset).limit(filters.limit)
    return (await session.scalars(query)).all(), total


def add(session: AsyncSession, booking: Booking):
    session.add(booking)


async def delete(session: AsyncSession, booking: Booking):
    await session.delete(booking)


async def delete_expired(session: AsyncSession, booking_id: UUID | None = None):
    query = sql_delete(Booking).where(
        Booking.is_confirmed.is_(False),
        Booking.expires_at <= datetime.now(UTC),
    )
    if booking_id is not None:
        query = query.where(Booking.id == booking_id)
    await session.execute(query)


async def pending_deadlines(session: AsyncSession):
    query = select(Booking.id, Booking.expires_at).where(
        Booking.is_confirmed.is_(False), Booking.expires_at.is_not(None)
    )
    return (await session.execute(query)).all()


async def save_notification(
    session: AsyncSession, booking_id: UUID, check_in: date, check_out: date, message: str
):
    query = update(Booking).where(
        Booking.id == booking_id,
        Booking.is_confirmed.is_(True),
        Booking.check_in == check_in,
        Booking.check_out == check_out,
        Booking.notification.is_(None),
    )
    await session.execute(query.values(notification=message))
