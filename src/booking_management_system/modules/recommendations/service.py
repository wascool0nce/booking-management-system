from collections import Counter
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from . import repository

LIMIT = 5


async def recommend(session: AsyncSession, user_id: UUID):
    views = await repository.history(session, user_id)
    if not views:
        return await repository.popular_rooms(session, LIMIT)

    # При равном числе просмотров выбираем город, который смотрели последним.
    locations = Counter(location for location, price in views)
    favorite = locations.most_common(1)[0][0]
    average_price = sum(price for location, price in views) / len(views)
    return await repository.similar_rooms(session, user_id, favorite, average_price, LIMIT)
