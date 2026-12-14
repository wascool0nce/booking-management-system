from uuid import uuid4

from booking_management_system.modules.identity.models import User
from booking_management_system.security import password_hasher

ROOM = {
    "title": "Стандарт",
    "hotel_name": "Маяк",
    "location": "Казань",
    "description": "Номер с видом на реку",
    "price": 3000,
}


async def account(client, sessions, role="manager"):
    login = uuid4().hex
    async with sessions() as session:
        user = User(
            first_name="Анна", last_name="Иванова", login=login, role=role,
            password_hash=password_hasher.hash("test-password"),
        )
        session.add(user)
        await session.commit()
    response = await client.post("/auth/login", json={"login": login, "password": "test-password"})
    return {"Authorization": "Bearer " + response.json()["access_token"]}


async def add_room(client, headers, **fields):
    response = await client.post("/manager/rooms", headers=headers, json={**ROOM, **fields})
    assert response.status_code == 201
    return response.json()
