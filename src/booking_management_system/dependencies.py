from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from . import database
from .modules.identity import service
from .modules.identity.models import User


async def get_session() -> AsyncIterator[AsyncSession]:
    async with database.SessionLocal() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session)]


bearer = HTTPBearer(
    auto_error=False,
    description="Вставьте токен доступа из ответа на запрос входа без префикса Bearer.",
)


async def get_optional_user(
    session: Session,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User | None:
    if credentials is None:
        return None
    return await service.user_from_token(session, credentials.credentials, "access")


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


async def get_current_user(user: OptionalUser) -> User:
    if user is None:
        raise service.AuthenticationError("Укажите токен доступа")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
