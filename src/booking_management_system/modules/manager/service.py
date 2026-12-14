from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..bookings import repository as bookings
from ..bookings.schemas import BookingFilters, ManagerBookingPage
from ..bookings.service import validate_dates
from ..identity.models import User
from ..rooms import repository
from ..rooms.models import Room
from ..rooms.schemas import RoomCreate, RoomUpdate
from ..rooms.service import RoomNotFound, get_room


class ManagerRequired(Exception):
    pass


class RoomHasBookings(Exception):
    pass


def check_manager(user: User):
    if user.role != "manager":
        raise ManagerRequired("Доступ разрешён только управляющему")


async def list_rooms(session: AsyncSession, user: User):
    check_manager(user)
    return await repository.list_by_manager(session, user.id)


async def create_room(session: AsyncSession, user: User, data: RoomCreate) -> Room:
    check_manager(user)
    room = Room(manager_id=user.id, **data.model_dump())
    repository.add_room(session, room)
    await session.commit()
    return room


async def owned_room(session: AsyncSession, user: User, room_id: UUID) -> Room:
    check_manager(user)
    room = await get_room(session, room_id)
    if room.manager_id != user.id:
        raise RoomNotFound()
    return room


async def update_room(
    session: AsyncSession, user: User, room_id: UUID, data: RoomUpdate
) -> Room:
    room = await owned_room(session, user, room_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(room, field, value)
    await session.commit()
    return room


async def delete_room(session: AsyncSession, user: User, room_id: UUID):
    room = await owned_room(session, user, room_id)
    await repository.delete_room(session, room)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        # Внешний ключ не позволяет удалить номер с бронированиями.
        if getattr(error.orig, "sqlstate", None) in {"23001", "23503"}:
            raise RoomHasBookings() from error
        raise


async def list_bookings(session: AsyncSession, user: User, filters: BookingFilters):
    check_manager(user)
    if filters.check_in and filters.check_out:
        validate_dates(filters.check_in, filters.check_out)
    items, total = await bookings.list_by_manager(session, user.id, filters)
    return ManagerBookingPage(items=items, total=total, page=filters.page, limit=filters.limit)
