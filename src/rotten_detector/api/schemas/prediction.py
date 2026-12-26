from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class HistoryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Размер страницы",
        examples=[20],
    )
    offset: int = Field(
        default=0,
        ge=0,
        le=2**63 - 1,
        description="Пропустить записей",
        examples=[0],
    )
    product: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="Код товара из /forward",
        examples=["tomato"],
    )


class PredictionCreate(BaseModel):
    image_name: str = Field(min_length=1, max_length=512)
    image_md5: str = Field(min_length=32, max_length=32)
    model_name: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=64)
    product: str | None = Field(default=None, max_length=64)
    state: str | None = Field(default=None, max_length=16)
    confidence: float = Field(ge=0, le=1)
    needs_review: bool
    latency_ms: int = Field(ge=0)


class PredictionRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "image_name": "tomato.jpg",
                    "image_md5": "0123456789abcdef0123456789abcdef",
                    "created_at": "2026-12-26T12:00:00",
                    "model_name": "resnet18",
                    "label": "tomato_declined",
                    "product": "tomato",
                    "state": "declined",
                    "confidence": 0.91,
                    "needs_review": False,
                    "latency_ms": 42,
                }
            ]
        },
    )

    id: int
    image_name: str
    image_md5: str
    created_at: datetime
    model_name: str
    label: str
    product: str | None
    state: str | None
    confidence: float
    needs_review: bool
    latency_ms: int
