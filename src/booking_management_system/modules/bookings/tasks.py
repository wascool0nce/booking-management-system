import asyncio
import logging
from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from booking_management_system import database

from . import repository

timers: dict[tuple[UUID, datetime], asyncio.Task] = {}


async def delete_after_deadline(booking_id: UUID, deadline: datetime):
    # Пока таймер ждёт, соединение с базой не требуется.
    delay = (deadline - datetime.now(UTC)).total_seconds()
    await asyncio.sleep(max(0, delay))
    try:
        async with database.SessionLocal.begin() as session:
            await repository.delete_expired(session, booking_id)
    except SQLAlchemyError:
        logging.exception("Не удалось удалить просроченную бронь %s", booking_id)


async def schedule_cleanup(booking_id: UUID, deadline: datetime):
    """Запускает таймер без ожидания его завершения в обработчике запроса."""
    key = (booking_id, deadline)
    if key not in timers:
        task = asyncio.create_task(delete_after_deadline(booking_id, deadline))
        timers[key] = task
        task.add_done_callback(lambda _: timers.pop(key, None))


async def restore_timers():
    async with database.SessionLocal.begin() as session:
        await repository.delete_expired(session)
        deadlines = await repository.pending_deadlines(session)
    for booking_id, deadline in deadlines:
        await schedule_cleanup(booking_id, deadline)


async def stop_timers():
    pending = list(timers.values())
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)


async def notify(booking_id: UUID, title: str, check_in: date, check_out: date):
    message = (
        f"Бронирование номера «{title}» подтверждено. "
        f"Заезд {check_in:%d.%m.%Y}, выезд {check_out:%d.%m.%Y}."
    )
    async with database.SessionLocal.begin() as session:
        await repository.save_notification(session, booking_id, check_in, check_out, message)
