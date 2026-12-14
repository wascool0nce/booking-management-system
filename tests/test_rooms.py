import pytest
from sqlalchemy import select

from booking_management_system.modules.recommendations.models import RoomView

from .helpers import account, add_room

pytestmark = pytest.mark.anyio


@pytest.fixture
async def manager(client, sessions):
    return await account(client, sessions)


async def test_manage_rooms(client, manager):
    """Управляющий создаёт, изменяет и удаляет свой номер."""
    room = await add_room(client, manager)
    path = "/manager/rooms/" + room["id"]
    response = await client.get("/manager/rooms", headers=manager)
    assert response.json() == [room]
    updated = await client.patch(path, headers=manager, json={"price": 4200})
    assert updated.json() == {**room, "price": "4200.00"}
    assert (await client.delete(path, headers=manager)).status_code == 204
    assert (await client.get("/rooms/" + room["id"])).status_code == 404


async def test_manager_access(client, manager, sessions):
    """Гость, клиент и другой управляющий не могут удалить чужой номер."""
    room = await add_room(client, manager)
    path = "/manager/rooms/" + room["id"]
    other = await account(client, sessions)
    user = await account(client, sessions, "user")
    assert (await client.delete(path)).status_code == 401
    assert (await client.delete(path, headers=user)).status_code == 403
    assert (await client.delete(path, headers=other)).status_code == 404
    assert (await client.get("/manager/rooms", headers=other)).json() == []


async def test_room_details(client, manager, sessions):
    """Просмотр номера сохраняется только для вошедшего пользователя."""
    room = await add_room(client, manager)
    path = "/rooms/" + room["id"]
    assert (await client.get(path)).json() == room
    user = await account(client, sessions, "user")
    assert (await client.get(path, headers=user)).json() == room
    async with sessions() as session:
        views = await session.scalars(select(RoomView).where(RoomView.room_id == room["id"]))
        assert len(views.all()) == 1


async def test_search(client, manager):
    """Поиск учитывает город, границы цен и общее число результатов до пагинации."""
    for price in [1000, 2000, 3000, 4000]:
        await add_room(client, manager, location="Самара", price=price)
    await add_room(client, manager, location="Уфа", price=2500)
    params = {"location": "самар", "min_price": 2000, "max_price": 3000, "page": 2, "limit": 1}
    data = (await client.get("/rooms", params=params)).json()
    assert data["total"] == 2
    assert [room["price"] for room in data["items"]] == ["3000.00"]
    assert (await client.get("/rooms?check_in=2030-01-01")).status_code == 422


async def test_availability(client, manager, sessions):
    """Поиск исключает только подтверждённую бронь, а удаление запрещено при любой брони."""
    rooms = [await add_room(client, manager, location="Омск") for _ in range(2)]
    guest = await account(client, sessions, "user")
    for index, room in enumerate(rooms):
        data = {"room_id": room["id"], "check_in": "2030-01-02", "check_out": "2030-01-04"}
        response = await client.post("/bookings", headers=guest, json=data)
        assert response.status_code == 201
        if index == 0:
            confirm = "/bookings/" + response.json()["id"] + "/confirm"
            assert (await client.post(confirm, headers=guest)).status_code == 200

    path = "/rooms?location=Омск&check_out=2030-01-05&check_in="
    result = (await client.get(path + "2030-01-03")).json()
    assert result["items"] == [rooms[1]]
    assert (await client.get(path + "2030-01-04")).json()["total"] == 2
    for room in rooms:
        response = await client.delete("/manager/rooms/" + room["id"], headers=manager)
        assert response.status_code == 409
