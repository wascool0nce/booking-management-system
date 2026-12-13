import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection

from booking_management_system.database import Base, engine
from booking_management_system.modules.bookings.models import Booking
from booking_management_system.modules.identity.models import User
from booking_management_system.modules.recommendations.models import RoomView
from booking_management_system.modules.rooms.models import Room

fileConfig(context.config.config_file_name)
# Импорт моделей регистрирует таблицы в общей metadata для автогенерации.
target_metadata = Base.metadata


def run_migrations(connection: Connection | None = None) -> None:
    context.configure(
        connection=connection,
        url=engine.url,
        target_metadata=target_metadata,
        literal_binds=context.is_offline_mode(),
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(run_online())
