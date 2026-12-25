from typing import Literal

from pydantic import BaseModel


class InfoResponse(BaseModel):
    description: str
    active_model: str


class ModelInfo(BaseModel):
    name: str
    weights_file: str
    loaded: bool


class ModelsResponse(BaseModel):
    active_model: str
    hf_repo_id: str
    device: str
    classes: list[str]
    models: list[ModelInfo]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    active_model: str
    database: bool
