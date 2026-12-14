from fastapi import APIRouter

from booking_management_system.dependencies import CurrentUser, Session

from ..rooms.schemas import RoomResponse
from . import service

router = APIRouter(tags=["Рекомендации"])


@router.get(
    "/recommendations",
    summary="Рекомендации номеров",
    response_model=list[RoomResponse],
    response_description="До пяти подходящих номеров",
    responses={401: {"description": "Необходимо войти в систему"}},
)
async def recommendations(session: Session, user: CurrentUser):
    """Подбирает непросмотренные номера по городу и цене. Без истории показывает популярные номера."""
    return await service.recommend(session, user.id)
