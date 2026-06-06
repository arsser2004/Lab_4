import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.pagination import PaginationMeta

EventStatus = Literal["planned", "active", "completed"]

_EVENT_EXAMPLE = {
    "name": "Новый год",
    "description": "Главный праздник",
    "status": "planned",
    "target_date": "2027-01-01",
}


class EventCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": _EVENT_EXAMPLE})

    name: str = Field(..., min_length=1, max_length=255, description="Название события", examples=["Новый год"])
    description: str = Field(..., min_length=1, description="Описание", examples=["Главный праздник"])
    status: EventStatus = Field(default="planned", description="Статус: planned | active | completed")
    target_date: date = Field(..., description="Целевая дата отсчёта", examples=["2027-01-01"])


class EventPut(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": _EVENT_EXAMPLE})

    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    status: EventStatus
    target_date: date


class EventPatch(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"name": "Обновлённое название", "status": "active"}}
    )

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    status: EventStatus | None = None
    target_date: date | None = None


class EventResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Новый год",
                "description": "Главный праздник",
                "status": "planned",
                "target_date": "2027-01-01",
                "createdAt": "2026-05-29T12:00:00.000Z",
                "updatedAt": "2026-05-29T12:00:00.000Z",
            }
        },
    )

    id: uuid.UUID = Field(..., description="UUID события")
    name: str
    description: str
    status: str
    target_date: date = Field(..., description="Целевая дата")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")


class PaginatedEventsResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "data": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "Новый год",
                        "description": "Праздник",
                        "status": "planned",
                        "target_date": "2027-01-01",
                        "createdAt": "2026-05-29T12:00:00.000Z",
                        "updatedAt": "2026-05-29T12:00:00.000Z",
                    }
                ],
                "meta": {"total": 1, "page": 1, "limit": 10, "totalPages": 1},
            }
        }
    )

    data: list[EventResponse] = Field(..., description="Список событий текущего пользователя")
    meta: PaginationMeta
