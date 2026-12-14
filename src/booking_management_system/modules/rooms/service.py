from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from ..identity.models import User
from . import repository
from .models import Room
from .schemas import RoomFilters, RoomPage


class RoomNotFound(Exception):
    pass


async def search(session: AsyncSession, filters: RoomFilters) -> RoomPage:
    if (filters.check_in is None) != (filters.check_out is None):
        raise ValueError("Укажите обе даты проживания")
    if filters.check_in and filters.check_out <= filters.check_in:
        raise ValueError("Выезд должен быть позже заезда")
    if filters.min_price is not None and filters.max_price is not None:
        if filters.min_price > filters.max_price:
            raise ValueError("Минимальная цена превышает максимальную")

    rooms, total = await repository.search(session, filters)
    return RoomPage(items=rooms, total=total, page=filters.page, limit=filters.limit)


async def get_room(session: AsyncSession, room_id: UUID, user: User | None = None) -> Room:
    room = await repository.get_by_id(session, room_id)
    if room is None:
        raise RoomNotFound()
    if user:
        repository.add_view(session, room.id, user.id)
        await session.commit()
    return room
