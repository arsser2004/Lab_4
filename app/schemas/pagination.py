from pydantic import BaseModel, ConfigDict, Field


class PaginationParams(BaseModel):
    """Query-параметры пагинации для списковых эндпоинтов."""

    page: int = Field(default=1, ge=1, description="Номер страницы (с 1)", examples=[1])
    limit: int = Field(default=10, ge=1, le=100, description="Размер страницы (1–100)", examples=[10])


class PaginationMeta(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    total: int = Field(..., description="Всего записей", examples=[42])
    page: int = Field(..., examples=[1])
    limit: int = Field(..., examples=[10])
    total_pages: int = Field(..., serialization_alias="totalPages", examples=[5])
