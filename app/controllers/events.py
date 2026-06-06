"""
HTTP-эндпоинты /events. Все операции требуют авторизации;
редактирование только своих событий (owner_id).
"""

import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_cookie_auth
from app.models.user import User
from app.openapi.responses import EVENT_READ_ERRORS, EVENT_WRITE_ERRORS
from app.schemas.event import EventCreate, EventPatch, EventPut, EventResponse, PaginatedEventsResponse
from app.schemas.pagination import PaginationParams
from app.services.event_service import EventService

router = APIRouter(prefix="/events", tags=["Events"])


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    return EventService(db)


@router.get(
    "",
    response_model=PaginatedEventsResponse,
    response_model_by_alias=True,
    summary="Список событий",
    description="Возвращает paginated список активных событий текущего пользователя.",
    responses={200: {"description": "Список событий"}, **EVENT_READ_ERRORS},
)
def list_events(
    pagination: PaginationParams = Depends(),
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    return service.list_paginated(pagination, current_user.id)


@router.get(
    "/{event_id}",
    response_model=EventResponse,
    response_model_by_alias=True,
    summary="Событие по ID",
    responses={200: {"description": "Событие найдено"}, **EVENT_READ_ERRORS},
)
def get_event(
    event_id: uuid.UUID,
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    return service.get_by_id(event_id, current_user.id)


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    response_model_by_alias=True,
    summary="Создать событие",
    responses={201: {"description": "Событие создано"}, **EVENT_WRITE_ERRORS},
)
def create_event(
    data: EventCreate,
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    return service.create(data, current_user.id)


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    response_model_by_alias=True,
    summary="Полное обновление события",
    responses={200: {"description": "Событие обновлено"}, **EVENT_WRITE_ERRORS},
)
def replace_event(
    event_id: uuid.UUID,
    data: EventPut,
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    return service.replace(event_id, data, current_user.id)


@router.patch(
    "/{event_id}",
    response_model=EventResponse,
    response_model_by_alias=True,
    summary="Частичное обновление события",
    responses={200: {"description": "Событие обновлено"}, **EVENT_WRITE_ERRORS},
)
def patch_event(
    event_id: uuid.UUID,
    data: EventPatch,
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    return service.patch(event_id, data, current_user.id)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Мягкое удаление события",
    responses={204: {"description": "Событие удалено (soft delete)"}, **EVENT_READ_ERRORS},
)
def delete_event(
    event_id: uuid.UUID,
    current_user: User = Depends(require_cookie_auth),
    service: EventService = Depends(get_event_service),
):
    service.soft_delete(event_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
