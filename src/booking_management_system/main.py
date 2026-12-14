from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import database
from .config import settings
from .modules.bookings import tasks
from .modules.bookings.router import router as bookings_router
from .modules.bookings.service import BookingNotFound, InvalidBooking, RoomOccupied
from .modules.identity.router import router as auth_router
from .modules.identity.service import AuthenticationError
from .modules.manager.router import router as manager_router
from .modules.manager.service import ManagerRequired
from .modules.recommendations.router import router as recommendations_router
from .modules.rooms.router import router as rooms_router
from .modules.rooms.service import RoomNotFound


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await tasks.restore_timers()
        yield
    finally:
        await tasks.stop_timers()
        await database.engine.dispose()


app = FastAPI(title="Система бронирования номеров", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(rooms_router)
app.include_router(manager_router)
app.include_router(bookings_router)
app.include_router(recommendations_router)


@app.exception_handler(BookingNotFound)
async def booking_not_found(request: Request, error: BookingNotFound):
    return JSONResponse(status_code=404, content={"detail": "Бронирование не найдено"})


@app.exception_handler(RoomOccupied)
async def room_occupied(request: Request, error: RoomOccupied):
    return JSONResponse(status_code=409, content={"detail": "Номер занят на выбранные даты"})


@app.exception_handler(InvalidBooking)
async def invalid_booking(request: Request, error: InvalidBooking):
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(RoomNotFound)
async def room_not_found(request: Request, error: RoomNotFound):
    return JSONResponse(status_code=404, content={"detail": "Номер не найден"})


@app.exception_handler(ManagerRequired)
async def manager_required(request: Request, error: ManagerRequired):
    return JSONResponse(status_code=403, content={"detail": str(error)})


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    messages = {
        "missing": "Обязательное поле",
        "string_type": "Ожидается строка",
        "string_too_short": "Минимальное число символов — {min_length}",
        "string_too_long": "Максимальное число символов — {max_length}",
        "json_invalid": "Некорректный формат JSON",
        "model_attributes_type": "Ожидается объект JSON",
    }
    details = []
    for item in error.errors():
        message = messages.get(item["type"], "Некорректное значение")
        details.append({
            "loc": item["loc"],
            "type": item["type"],
            "msg": message.format(**item.get("ctx", {})),
        })
    return JSONResponse(status_code=422, content={"detail": details})


@app.exception_handler(AuthenticationError)
async def authentication_error(request: Request, error: AuthenticationError):
    return JSONResponse(
        status_code=401,
        content={"detail": str(error)},
        headers={"WWW-Authenticate": "Bearer"},
    )


def main() -> None:
    uvicorn.run(app, port=settings.api_port)
