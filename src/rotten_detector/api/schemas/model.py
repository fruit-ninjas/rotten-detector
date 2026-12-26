from typing import Literal

from pydantic import BaseModel, ConfigDict


class InfoResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "description": (
                        "Сервис определяет вид и состояние фруктов и овощей по фото."
                    ),
                    "active_model": "resnet18",
                }
            ]
        }
    )

    description: str
    active_model: str


class ModelInfo(BaseModel):
    name: str
    weights_file: str
    loaded: bool


class ModelsResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "active_model": "resnet18",
                    "hf_repo_id": "robotomize/resnet18_rot_v1",
                    "device": "cpu",
                    "classes": ["bananas_accepted", "tomato_declined"],
                    "models": [
                        {
                            "name": "resnet18",
                            "weights_file": "resnet18_best.pth",
                            "loaded": True,
                        }
                    ],
                }
            ]
        }
    )

    active_model: str
    hf_repo_id: str
    device: str
    classes: list[str]
    models: list[ModelInfo]


class HealthResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"status": "ok", "active_model": "resnet18", "database": True}
            ]
        }
    )

    status: Literal["ok", "degraded"]
    active_model: str
    database: bool
