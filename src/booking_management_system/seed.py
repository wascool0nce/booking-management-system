"""Добавить управляющего и три номера для демонстрации через Swagger."""

import asyncio
from secrets import token_urlsafe

from .database import SessionLocal, engine
from .modules.identity.models import User
from .modules.identity.repository import get_by_login
from .modules.rooms.models import Room
from .security import password_hasher


async def seed():
    async with SessionLocal() as session:
        if await get_by_login(session, "demo_manager"):
            print("Логин demo_manager уже занят. Данные не изменены.")
            return

        password = token_urlsafe(12)
        manager = User(
            first_name="Анна",
            last_name="Соколова",
            login="demo_manager",
            password_hash=password_hasher.hash(password),
            role="manager",
        )
        session.add(manager)
        await session.flush()

        rooms = [
            ("Стандарт", "Маяк", "Казань", "Одна двуспальная кровать", 3000),
            ("Люкс", "Маяк", "Казань", "Балкон с видом на реку", 5500),
            ("Семейный", "Волга", "Самара", "Две комнаты на четверых", 4200),
        ]
        for title, hotel, city, description, price in rooms:
            session.add(Room(
                title=title, hotel_name=hotel, location=city,
                description=description, price=price, manager_id=manager.id,
            ))
        await session.commit()
        print(f"Логин управляющего — {manager.login}\nПароль — {password}")


async def main():
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
