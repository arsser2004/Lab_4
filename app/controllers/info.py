"""Публичный эндпоинт Lab_1 — дни до Нового года."""

from fastapi import APIRouter

from app.openapi.responses import PUBLIC_ERRORS
from app.schemas.info import InfoResponse

router = APIRouter(tags=["Info"])


def days_until_new_year() -> int:
    from datetime import date

    today = date.today()
    next_year = today.year + 1
    next_new_year = date(next_year, 1, 1)

    if today.month == 1 and today.day == 1:
        return (next_new_year - today).days

    current_new_year = date(today.year, 1, 1)
    if today > current_new_year:
        return (next_new_year - today).days
    return (current_new_year - today).days


@router.get(
    "/info",
    response_model=InfoResponse,
    summary="Дней до Нового года",
    description="Вычисляет количество дней от текущей даты до 1 января следующего года (Lab_1).",
    responses={200: {"description": "Успешный ответ"}, **PUBLIC_ERRORS},
)
async def get_info() -> InfoResponse:
    return InfoResponse(days_before_new_year=days_until_new_year())
