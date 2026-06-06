from pydantic import BaseModel, ConfigDict, Field


class MessageResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"detail": "Logged out"}})

    detail: str = Field(..., min_length=1, description="Текстовое сообщение", examples=["Logged out"])
