import pytest

from .helpers import account, add_room

pytestmark = pytest.mark.anyio


async def test_personal_recommendations(client, sessions):
    """Учитываются повторные просмотры, средняя цена и город. Просмотренные номера исключаются."""
    manager = await account(client, sessions)
    guest = await account(client, sessions, "user")
    first = await add_room(client, manager, location="Тула", price=2000)
    second = await add_room(client, manager, location="Орёл", price=5000)
    for room in [first, first, second]:
        response = await client.get("/rooms/" + room["id"], headers=guest)
        assert response.status_code == 200

    # Средняя цена по трём просмотрам равна 3000.
    candidates = []
    for price in [3500, 3050, 3800, 4100, 4500, 4800]:
        room = await add_room(client, manager, location="Тула", price=price)
        candidates.append(room)

    response = await client.get("/recommendations", headers=guest)
    assert response.status_code == 200
    assert response.json() == [candidates[1], candidates[0], *candidates[2:5]]


async def test_popular_rooms(client, sessions):
    """Новый пользователь видит популярный номер, даже если его просматривал другой гость."""
    manager = await account(client, sessions)
    viewer = await account(client, sessions, "user")
    newcomer = await account(client, sessions, "user")
    room = await add_room(client, manager, location="Сочи")
    for _ in range(3):
        await client.get("/rooms/" + room["id"], headers=viewer)
    response = await client.get("/recommendations", headers=newcomer)
    assert response.json()[0] == room
    assert room not in (await client.get("/recommendations", headers=viewer)).json()


async def test_recommendations_require_login(client):
    """Без авторизации история просмотров недоступна."""
    assert (await client.get("/recommendations")).status_code == 401
