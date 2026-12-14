import asyncio
from datetime import timedelta

import pytest

from booking_management_system.modules.bookings import service

from .helpers import account, add_room

pytestmark = pytest.mark.anyio


@pytest.fixture
async def guest(client, sessions):
    return await account(client, sessions, "user")


@pytest.fixture
async def stay(client, sessions):
    manager = await account(client, sessions)
    room = await add_room(client, manager)
    return {"room_id": room["id"], "check_in": "2030-06-01", "check_out": "2030-06-04"}


async def create(client, guest, stay):
    response = await client.post("/bookings", headers=guest, json=stay)
    assert response.status_code == 201
    return "/bookings/" + response.json()["id"]


async def test_booking_lifecycle(client, guest, stay):
    """Бронь можно подтвердить, изменить с пересчётом цены и удалить."""
    path = await create(client, guest, stay)
    booking = (await client.get(path, headers=guest)).json()
    assert booking["room"]["id"] == stay["room_id"]
    assert booking["total_price"] == "9000.00"
    assert not booking["is_confirmed"]
    confirmed = await client.post(path + "/confirm", headers=guest)
    assert confirmed.json()["is_confirmed"]
    assert confirmed.json()["expires_at"] is None
    notification = (await client.get(path, headers=guest)).json()["notification"]
    assert "Стандарт" in notification and "01.06.2030" in notification and "04.06.2030" in notification
    changed = await client.patch(path, headers=guest, json={"check_out": "2030-06-05"})
    assert changed.json()["total_price"] == "12000.00"
    assert not changed.json()["is_confirmed"]
    assert changed.json()["notification"] is None
    assert changed.json()["expires_at"] > booking["expires_at"]
    assert (await client.delete(path, headers=guest)).status_code == 204
    assert (await client.get(path, headers=guest)).status_code == 404


async def test_my_bookings(client, guest, stay):
    """Фильтры учитывают пересечение периода и статус, а общее число не зависит от страницы."""
    path = await create(client, guest, stay)
    await create(client, guest, stay)
    await client.post(path + "/confirm", headers=guest)
    page = (await client.get("/bookings?page=2&limit=1", headers=guest)).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    params = {"check_in": "2030-06-02", "check_out": "2030-06-06", "is_confirmed": True}
    data = (await client.get("/bookings", headers=guest, params=params)).json()
    assert data["total"] == 1 and data["items"][0]["is_confirmed"]
    params["check_in"] = "2030-06-04"
    assert (await client.get("/bookings", headers=guest, params=params)).json()["total"] == 0


async def test_private_booking(client, guest, stay, sessions):
    """Чужую бронь нельзя увидеть, изменить, подтвердить или удалить."""
    path = await create(client, guest, stay)
    other = await account(client, sessions, "user")
    assert (await client.get(path)).status_code == 401
    assert (await client.get("/bookings", headers=other)).json()["total"] == 0
    assert (await client.get(path, headers=other)).status_code == 404
    change = await client.patch(path, headers=other, json={"check_out": "2030-06-05"})
    assert change.status_code == 404
    assert (await client.post(path + "/confirm", headers=other)).status_code == 404
    assert (await client.delete(path, headers=other)).status_code == 404


async def test_competing_confirmations(client, guest, sessions, stay):
    """При одновременном подтверждении пересекающихся броней проходит только одна."""
    other = await account(client, sessions, "user")
    first = await create(client, guest, stay)
    second = await create(client, other, {**stay, "check_in": "2030-06-02"})
    results = await asyncio.gather(
        client.post(first + "/confirm", headers=guest),
        client.post(second + "/confirm", headers=other),
    )
    assert sorted(response.status_code for response in results) == [200, 409]
    conflict = await client.post("/bookings", headers=guest, json=stay)
    assert conflict.status_code == 409
    adjacent = {**stay, "check_in": "2030-06-04", "check_out": "2030-06-06"}
    path = await create(client, guest, adjacent)
    change = await client.patch(path, headers=guest, json={"check_in": "2030-06-03"})
    assert change.status_code == 409
    invalid = await client.patch(path, headers=guest, json={"check_out": "2030-06-04"})
    assert invalid.status_code == 422


async def test_expired_booking(client, guest, sessions, monkeypatch):
    """Истёкшую бронь нельзя подтвердить, а её удаление позволяет удалить сам номер."""
    manager = await account(client, sessions)
    room = await add_room(client, manager)
    monkeypatch.setattr(service, "CONFIRMATION_TIMEOUT", timedelta(milliseconds=200))
    data = {"room_id": room["id"], "check_in": "2030-06-01", "check_out": "2030-06-04"}
    path = await create(client, guest, data)
    await asyncio.sleep(0.4)
    assert (await client.get(path, headers=guest)).status_code == 404
    assert (await client.post(path + "/confirm", headers=guest)).status_code == 404
    response = await client.delete("/manager/rooms/" + room["id"], headers=manager)
    assert response.status_code == 204


async def test_confirmation_survives_deadline(client, guest, stay, monkeypatch):
    """Старый таймер не удаляет бронь с новыми датами или подтверждённую бронь."""
    monkeypatch.setattr(service, "CONFIRMATION_TIMEOUT", timedelta(milliseconds=500))
    path = await create(client, guest, stay)
    confirmed = await create(client, guest, stay)
    response = await client.post(confirmed + "/confirm", headers=guest)
    assert response.status_code == 200
    monkeypatch.setattr(service, "CONFIRMATION_TIMEOUT", timedelta(minutes=30))
    dates = {"check_in": "2030-06-04", "check_out": "2030-06-07"}
    changed = await client.patch(path, headers=guest, json=dates)
    assert changed.status_code == 200
    await asyncio.sleep(0.6)
    assert (await client.get(path, headers=guest)).status_code == 200
    assert (await client.get(confirmed, headers=guest)).json()["notification"]
