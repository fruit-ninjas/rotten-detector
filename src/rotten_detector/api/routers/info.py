from typing import Annotated

from fastapi import APIRouter, Depends

from rotten_detector.api.deps import get_loaded_model
from rotten_detector.api.ml import LoadedModel
from rotten_detector.api.schemas.model import InfoResponse

router = APIRouter()


@router.get(
    "/info",
    summary="Назначение сервиса и активная модель",
    description=(
        "Кратко описывает сервис и возвращает имя модели, которая сейчас загружена."
    ),
)
def get_info(loaded: Annotated[LoadedModel, Depends(get_loaded_model)]) -> InfoResponse:
    return InfoResponse(
        description="Сервис определяет вид и состояние фруктов и овощей по фото.",
        active_model=loaded.name,
    )
