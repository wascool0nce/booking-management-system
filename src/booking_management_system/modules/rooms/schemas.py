from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Price = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class RoomCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Text = Field(title="Название номера")
    hotel_name: Text = Field(title="Название отеля")
    location: Text = Field(title="Местоположение")
    description: Text = Field(title="Описание")
    price: Price = Field(title="Цена за сутки")


class RoomUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Text | None = Field(None, title="Название номера")
    hotel_name: Text | None = Field(None, title="Название отеля")
    location: Text | None = Field(None, title="Местоположение")
    description: Text | None = Field(None, title="Описание")
    price: Price | None = Field(None, title="Цена за сутки")

    @model_validator(mode="after")
    def validate_changes(self):
        changes = self.model_dump(exclude_unset=True)
        if not changes or None in changes.values():
            raise ValueError("Укажите хотя бы одно поле и не передавайте null")
        return self


class RoomResponse(RoomCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID = Field(title="Идентификатор номера")

    @field_serializer("price")
    def format_price(self, price: Decimal) -> str:
        return f"{price:.2f}"


class RoomFilters(BaseModel):
    location: Text | None = Field(None, description="Город или часть названия")
    min_price: Decimal | None = Field(None, ge=0, description="Минимальная цена за сутки")
    max_price: Decimal | None = Field(None, ge=0, description="Максимальная цена за сутки")
    check_in: date | None = Field(None, description="Дата заезда")
    check_out: date | None = Field(None, description="Дата выезда")
    page: int = Field(1, ge=1, le=1_000_000, description="Номер страницы")
    limit: int = Field(10, ge=1, le=100, description="Номеров на странице")


class RoomPage(BaseModel):
    items: list[RoomResponse] = Field(title="Номера")
    total: int = Field(title="Всего найдено")
    page: int = Field(title="Номер страницы")
    limit: int = Field(title="Размер страницы")
