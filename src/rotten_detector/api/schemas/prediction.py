from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    model_config = ConfigDict(from_attributes=True)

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
