from uuid import uuid4

import pytest

pytestmark = pytest.mark.anyio


@pytest.fixture
def user():
    return {
        "first_name": "Иван",
        "last_name": "Иванов",
        "login": uuid4().hex,
        "password": "test-password",
    }


@pytest.fixture
async def tokens(client, user):
    await client.post("/auth/register", json=user)
    response = await client.post(
        "/auth/login", json={"login": user["login"], "password": user["password"]}
    )
    assert response.status_code == 200
    return response.json()


async def test_register(client, user):
    """Регистрация выдаёт роль пользователя, скрывает пароль и запрещает повторный логин."""
    response = await client.post("/auth/register", json={**user, "role": "manager"})
    assert response.status_code == 201
    assert response.json()["role"] == "user"
    assert set(response.json()) == {"id", "first_name", "last_name", "login", "role"}
    assert (await client.post("/auth/register", json=user)).status_code == 409


async def test_login_and_me(client, user, tokens):
    """После входа пользователь получает свой профиль."""
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    response = await client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["login"] == user["login"]


async def test_wrong_password(client, user):
    """Вход с неверным паролем отклоняется."""
    await client.post("/auth/register", json=user)
    response = await client.post(
        "/auth/login", json={"login": user["login"], "password": "incorrect"}
    )
    assert response.status_code == 401


async def test_refresh(client, tokens):
    """Новый токен доступа позволяет получить профиль."""
    response = await client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/auth/me", headers=headers)).status_code == 200


async def test_token_types(client, tokens):
    """Токены доступа и обновления нельзя использовать друг вместо друга."""
    assert (await client.get("/auth/me")).status_code == 401
    headers = {"Authorization": "Bearer " + tokens["refresh_token"]}
    assert (await client.get("/auth/me", headers=headers)).status_code == 401
    response = await client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert response.status_code == 401


async def test_change_password(client, user, tokens):
    """После смены пароля старые токены недействительны, а новый пароль подходит для входа."""
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    response = await client.patch(
        "/auth/password",
        headers=headers,
        json={"old_password": user["password"], "new_password": "new-password"},
    )
    assert response.status_code == 204
    assert (await client.get("/auth/me", headers=headers)).status_code == 401
    refresh = await client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh.status_code == 401
    login = await client.post(
        "/auth/login", json={"login": user["login"], "password": "new-password"}
    )
    assert login.status_code == 200
