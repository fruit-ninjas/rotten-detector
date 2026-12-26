from typing import Annotated

from fastapi import APIRouter, Depends

from rotten_detector.api.config import initialize_settings
from rotten_detector.api.deps import get_loaded_model
from rotten_detector.api.ml import LoadedModel
from rotten_detector.api.ml.catalog import WEIGHT_FILES
from rotten_detector.api.schemas.model import ModelInfo, ModelsResponse

router = APIRouter()


@router.get(
    "/models",
    response_model=ModelsResponse,
    summary="Список доступных моделей",
    description=(
        "Возвращает активную модель, устройство, список классов и файлы весов. "
        "Поле loaded показывает, какая модель сейчас используется."
    ),
)
def list_models(
    loaded: Annotated[LoadedModel, Depends(get_loaded_model)],
) -> ModelsResponse:
    settings = initialize_settings()
    models = [
        ModelInfo(
            name=name,
            weights_file=weights_file,
            loaded=name == loaded.name,
        )
        for name, weights_file in WEIGHT_FILES.items()
    ]
    return ModelsResponse(
        active_model=loaded.name,
        hf_repo_id=settings.hf_repo_id,
        device=str(loaded.device),
        classes=loaded.classes,
        models=models,
    )
