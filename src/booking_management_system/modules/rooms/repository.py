from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..bookings.repository import occupied
from ..recommendations.models import RoomView
from .models import Room
from .schemas import RoomFilters


async def get_by_id(session: AsyncSession, room_id: UUID) -> Room | None:
    return await session.get(Room, room_id)


async def search(session: AsyncSession, filters: RoomFilters):
    query = select(Room)
    if filters.location:
        query = query.where(Room.location.icontains(filters.location, autoescape=True))
    if filters.min_price is not None:
        query = query.where(Room.price >= filters.min_price)
    if filters.max_price is not None:
        query = query.where(Room.price <= filters.max_price)
    if filters.check_in and filters.check_out:
        query = query.where(~occupied(Room.id, filters.check_in, filters.check_out))

    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    offset = (filters.page - 1) * filters.limit
    query = query.order_by(Room.price, Room.id).offset(offset).limit(filters.limit)
    return (await session.scalars(query)).all(), total


async def list_by_manager(session: AsyncSession, manager_id: UUID):
    query = select(Room).where(Room.manager_id == manager_id).order_by(Room.title, Room.id)
    return (await session.scalars(query)).all()


def add_view(session: AsyncSession, room_id: UUID, user_id: UUID):
    session.add(RoomView(room_id=room_id, user_id=user_id))


def add_room(session: AsyncSession, room: Room):
    session.add(room)


async def delete_room(session: AsyncSession, room: Room):
    await session.delete(room)
