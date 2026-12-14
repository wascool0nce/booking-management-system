import pytest

from .helpers import account, add_room

pytestmark = pytest.mark.anyio


async def test_manager_bookings(client, sessions):
    """Управляющий видит брони своих номеров и может фильтровать их по статусу и датам."""
    manager = await account(client, sessions)
    other = await account(client, sessions)
    guest = await account(client, sessions, "user")
    guest_id = (await client.get("/auth/me", headers=guest)).json()["id"]
    bookings = []
    for owner in (manager, manager, other):
        room = await add_room(client, owner)
        data = {"room_id": room["id"], "check_in": "2030-04-01", "check_out": "2030-04-04"}
        created = await client.post("/bookings", headers=guest, json=data)
        bookings.append(created.json()["id"])

    confirmed = await client.post(f"/bookings/{bookings[0]}/confirm", headers=guest)
    assert confirmed.status_code == 200
    response = await client.get("/manager/bookings?limit=1", headers=manager)
    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1

    params = {"is_confirmed": True, "check_in": "2030-04-03"}
    filtered = await client.get("/manager/bookings", params=params, headers=manager)
    item, = filtered.json()["items"]
    assert item["id"] == bookings[0] and item["user_id"] == guest_id
    assert "notification" not in item
    params["check_in"] = "2030-04-04"
    empty = await client.get("/manager/bookings", params=params, headers=manager)
    assert empty.json()["total"] == 0

    other_page = await client.get("/manager/bookings", headers=other)
    assert [row["id"] for row in other_page.json()["items"]] == [bookings[2]]


async def test_manager_bookings_access(client, sessions):
    """Без роли управляющего нельзя просмотреть список бронирований отеля."""
    guest = await account(client, sessions, "user")
    assert (await client.get("/manager/bookings")).status_code == 401
    assert (await client.get("/manager/bookings", headers=guest)).status_code == 403
