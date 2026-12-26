from typing import Annotated

from fastapi import APIRouter, Depends

from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.deps import get_loaded_model, get_prediction_repository
from rotten_detector.api.ml import LoadedModel
from rotten_detector.api.schemas.model import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    summary="Проверка готовности сервиса",
    description=(
        "Показывает, загружена ли модель и отвечает ли база. "
        "Если база недоступна, status будет degraded."
    ),
)
def get_health(
    loaded: Annotated[LoadedModel, Depends(get_loaded_model)],
    repository: Annotated[PredictionRepository, Depends(get_prediction_repository)],
) -> HealthResponse:
    db_ok = repository.ping()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        active_model=loaded.name,
        database=db_ok,
    )
