from datetime import timedelta

from jwt import InvalidTokenError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from booking_management_system import security

from . import repository
from .models import User
from .schemas import ChangePasswordRequest, LoginRequest, RegisterRequest, Tokens


class LoginTaken(Exception):
    pass


class AuthenticationError(Exception):
    pass


async def register(session: AsyncSession, data: RegisterRequest) -> User:
    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        login=data.login,
        password_hash=await run_in_threadpool(security.password_hasher.hash, data.password),
    )
    repository.add_user(session, user)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise LoginTaken("Логин уже занят") from error
        raise
    return user


def issue_tokens(user: User) -> Tokens:
    return Tokens(
        access_token=security.create_token(
            user.id, user.password_hash, "access", timedelta(minutes=30)
        ),
        refresh_token=security.create_token(
            user.id, user.password_hash, "refresh", timedelta(days=7)
        ),
    )


async def login(session: AsyncSession, data: LoginRequest) -> Tokens:
    user = await repository.get_by_login(session, data.login)
    if not user or not await run_in_threadpool(
        security.password_hasher.verify, data.password, user.password_hash
    ):
        raise AuthenticationError("Неверный логин или пароль")
    return issue_tokens(user)


async def user_from_token(session: AsyncSession, token: str, kind: str) -> User:
    try:
        user_id, version = security.decode_token(token, kind)
    except (InvalidTokenError, ValueError) as error:
        raise AuthenticationError("Недействительный токен") from error

    user = await repository.get_by_id(session, user_id)
    if not user or version != security.password_version(user.password_hash):
        raise AuthenticationError("Недействительный токен")
    return user


async def change_password(
    session: AsyncSession, user: User, data: ChangePasswordRequest
) -> None:
    if not await run_in_threadpool(
        security.password_hasher.verify, data.old_password, user.password_hash
    ):
        raise AuthenticationError("Неверный текущий пароль")
    user.password_hash = await run_in_threadpool(
        security.password_hasher.hash, data.new_password
    )
    await session.commit()
