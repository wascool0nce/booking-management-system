from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterRequest(BaseModel):
    first_name: Name = Field(title="Имя")
    last_name: Name = Field(title="Фамилия")
    login: Name = Field(title="Логин")
    password: Password = Field(title="Пароль")


class LoginRequest(BaseModel):
    login: Name = Field(title="Логин")
    password: str = Field(title="Пароль")


class UserResponse(BaseModel):
    id: UUID = Field(title="Идентификатор пользователя")
    first_name: str = Field(title="Имя")
    last_name: str = Field(title="Фамилия")
    login: str = Field(title="Логин")
    role: str = Field(title="Роль")


class Tokens(BaseModel):
    access_token: str = Field(title="Токен доступа")
    refresh_token: str = Field(title="Токен обновления")
    token_type: str = Field(default="bearer", title="Тип токена")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(title="Токен обновления")


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(title="Текущий пароль")
    new_password: Password = Field(title="Новый пароль")
