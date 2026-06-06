"""
CRUD событий с soft delete и пагинацией. Доступ только к записям текущего владельца (owner_id).
"""

import math
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.event import Event
from app.schemas.event import EventCreate, EventPatch, EventPut, EventResponse, PaginatedEventsResponse
from app.schemas.pagination import PaginationMeta, PaginationParams


class EventService:
    """Сервис предметной области «события обратного отсчёта»."""

    def __init__(self, db: Session):
        self.db = db

    def _active_filter(self):
        return Event.deleted_at.is_(None)

    def _owner_filter(self, owner_id: uuid.UUID):
        return Event.owner_id == owner_id

    def _get_active_by_id(self, event_id: uuid.UUID, owner_id: uuid.UUID) -> Event:
        event = self.db.scalar(
            select(Event).where(
                Event.id == event_id,
                self._active_filter(),
                self._owner_filter(owner_id),
            )
        )
        if event is None:
            other = self.db.scalar(
                select(Event).where(Event.id == event_id, self._active_filter())
            )
            if other is not None and other.owner_id != owner_id:
                raise ForbiddenError("You do not have permission to access this event")
            raise NotFoundError("Event not found")
        return event

    def _check_name_conflict(
        self,
        name: str,
        owner_id: uuid.UUID,
        exclude_id: uuid.UUID | None = None,
    ) -> None:
        query = select(Event).where(
            Event.name == name,
            self._active_filter(),
            self._owner_filter(owner_id),
        )
        if exclude_id is not None:
            query = query.where(Event.id != exclude_id)
        if self.db.scalar(query) is not None:
            raise ConflictError(f"Event with name '{name}' already exists")

    def create(self, data: EventCreate, owner_id: uuid.UUID) -> EventResponse:
        self._check_name_conflict(data.name, owner_id)
        event = Event(
            owner_id=owner_id,
            name=data.name,
            description=data.description,
            status=data.status,
            target_date=data.target_date,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return EventResponse.model_validate(event)

    def get_by_id(self, event_id: uuid.UUID, owner_id: uuid.UUID) -> EventResponse:
        event = self._get_active_by_id(event_id, owner_id)
        return EventResponse.model_validate(event)

    def list_paginated(self, params: PaginationParams, owner_id: uuid.UUID) -> PaginatedEventsResponse:
        base_filter = (self._active_filter(), self._owner_filter(owner_id))
        total = self.db.scalar(
            select(func.count()).select_from(Event).where(*base_filter)
        ) or 0
        offset = (params.page - 1) * params.limit
        events = self.db.scalars(
            select(Event)
            .where(*base_filter)
            .order_by(Event.created_at.desc())
            .offset(offset)
            .limit(params.limit)
        ).all()
        total_pages = math.ceil(total / params.limit) if total > 0 else 0
        return PaginatedEventsResponse(
            data=[EventResponse.model_validate(e) for e in events],
            meta=PaginationMeta(
                total=total,
                page=params.page,
                limit=params.limit,
                total_pages=total_pages,
            ),
        )

    def replace(self, event_id: uuid.UUID, data: EventPut, owner_id: uuid.UUID) -> EventResponse:
        event = self._get_active_by_id(event_id, owner_id)
        self._check_name_conflict(data.name, owner_id, exclude_id=event_id)
        event.name = data.name
        event.description = data.description
        event.status = data.status
        event.target_date = data.target_date
        event.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(event)
        return EventResponse.model_validate(event)

    def patch(self, event_id: uuid.UUID, data: EventPatch, owner_id: uuid.UUID) -> EventResponse:
        event = self._get_active_by_id(event_id, owner_id)
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            return EventResponse.model_validate(event)
        if "name" in updates:
            self._check_name_conflict(updates["name"], owner_id, exclude_id=event_id)
        for field, value in updates.items():
            setattr(event, field, value)
        event.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(event)
        return EventResponse.model_validate(event)

    def soft_delete(self, event_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        event = self._get_active_by_id(event_id, owner_id)
        event.deleted_at = datetime.now(timezone.utc)
        self.db.commit()
