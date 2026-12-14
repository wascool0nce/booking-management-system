from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..rooms.models import Room
from .models import RoomView


async def history(session: AsyncSession, user_id: UUID):
    query = (
        select(func.lower(Room.location), Room.price)
        .join(RoomView, RoomView.room_id == Room.id)
        .where(RoomView.user_id == user_id)
        .order_by(RoomView.viewed_at.desc(), RoomView.id)
    )
    return (await session.execute(query)).all()


async def similar_rooms(
    session: AsyncSession, user_id: UUID, location: str, average_price: Decimal, limit: int
):
    viewed = select(RoomView.room_id).where(RoomView.user_id == user_id)
    query = (
        select(Room)
        .where(Room.id.not_in(viewed))
        .order_by(
            (func.lower(Room.location) == location).desc(),
            func.abs(Room.price - average_price),
            Room.id,
        )
        .limit(limit)
    )
    return (await session.scalars(query)).all()


async def popular_rooms(session: AsyncSession, limit: int):
    query = (
        select(Room)
        .outerjoin(RoomView, RoomView.room_id == Room.id)
        .group_by(Room.id)
        .order_by(func.count(RoomView.id).desc(), Room.price, Room.id)
        .limit(limit)
    )
    return (await session.scalars(query)).all()
