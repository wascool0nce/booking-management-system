from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ..rooms.schemas import RoomResponse


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    room_id: UUID = Field(title="Идентификатор номера")
    check_in: date = Field(title="Дата заезда")
    check_out: date = Field(title="Дата выезда")


class BookingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    check_in: date | None = Field(None, title="Новая дата заезда")
    check_out: date | None = Field(None, title="Новая дата выезда")


class BookingDetails(BookingCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(title="Идентификатор бронирования")
    total_price: Decimal = Field(title="Стоимость проживания")
    is_confirmed: bool = Field(title="Бронь подтверждена")
    expires_at: datetime | None = Field(title="Срок подтверждения брони")
    room: RoomResponse = Field(title="Номер")


class BookingResponse(BookingDetails):
    notification: str | None = Field(title="Уведомление о подтверждении")


class ManagerBooking(BookingDetails):
    user_id: UUID = Field(title="Идентификатор гостя")


class BookingFilters(BaseModel):
    check_in: date | None = Field(None, description="Начало периода включительно")
    check_out: date | None = Field(None, description="Конец периода без дня выезда")
    is_confirmed: bool | None = Field(None, description="Статус подтверждения")
    page: int = Field(1, ge=1, le=1_000_000, description="Номер страницы")
    limit: int = Field(10, ge=1, le=100, description="Бронирований на странице")


class PageInfo(BaseModel):
    total: int = Field(title="Всего найдено")
    page: int = Field(title="Номер страницы")
    limit: int = Field(title="Размер страницы")


class BookingPage(PageInfo):
    items: list[BookingResponse] = Field(title="Бронирования")


class ManagerBookingPage(PageInfo):
    items: list[ManagerBooking] = Field(title="Бронирования номеров управляющего")
