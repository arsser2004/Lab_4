from pydantic import BaseModel, ConfigDict, Field


class InfoResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"days_before_new_year": 217}})

    days_before_new_year: int = Field(
        ...,
        ge=0,
        description="Количество дней до 1 января следующего года",
        examples=[365],
    )
