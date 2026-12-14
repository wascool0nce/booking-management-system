from fastapi import APIRouter, HTTPException

from booking_management_system.dependencies import CurrentUser, Session

from . import service
from .schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    Tokens,
    UserResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Авторизация"],
    responses={422: {"description": "Ошибка в данных запроса"}},
)


@router.post(
    "/register", response_model=UserResponse, status_code=201,
    summary="Регистрация",
    response_description="Пользователь зарегистрирован",
    responses={409: {"description": "Логин уже занят"}},
)
async def register(data: RegisterRequest, session: Session):
    """Создаёт учётную запись с ролью пользователя. Логин должен быть уникальным, пароль — от 8 до 128 символов."""
    try:
        return await service.register(session, data)
    except service.LoginTaken as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.post(
    "/login",
    summary="Вход",
    responses={401: {"description": "Неверный логин или пароль"}},
    response_description="Вход выполнен",
)
async def login(data: LoginRequest, session: Session) -> Tokens:
    """Проверяет логин и пароль. Выдаёт токен доступа на 30 минут и токен обновления на 7 дней."""
    return await service.login(session, data)


@router.post(
    "/refresh",
    summary="Обновление токенов",
    responses={401: {"description": "Недействительный токен"}},
    response_description="Токены обновлены",
)
async def refresh(data: RefreshRequest, session: Session) -> Tokens:
    """Выдаёт новую пару токенов по действующему токену обновления."""
    user = await service.user_from_token(session, data.refresh_token, "refresh")
    return service.issue_tokens(user)


@router.get(
    "/me", response_model=UserResponse,
    summary="Профиль пользователя",
    responses={401: {"description": "Недействительный токен"}},
    response_description="Профиль получен",
)
async def me(user: CurrentUser):
    """Возвращает данные пользователя, которому принадлежит токен доступа."""
    return user


@router.patch(
    "/password", status_code=204,
    summary="Смена пароля",
    responses={401: {"description": "Неверный текущий пароль или токен доступа"}},
    response_description="Пароль изменён",
)
async def change_password(data: ChangePasswordRequest, user: CurrentUser, session: Session):
    """Проверяет текущий пароль и устанавливает новый. После смены пароля нужно войти заново."""
    await service.change_password(session, user, data)
