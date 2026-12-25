import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from PIL import UnidentifiedImageError

from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.deps import (
    get_loaded_model,
    get_prediction_repository,
    require_admin,
)
from rotten_detector.api.ml import LoadedModel, predict
from rotten_detector.api.schemas.prediction import PredictionCreate, PredictionRead

router = APIRouter()


@router.post(
    "/forward",
    response_model=PredictionRead,
    dependencies=[Depends(require_admin)],
    summary="Предсказание по изображению (только для администратора)",
    responses={
        401: {"description": "Требуется авторизация"},
        403: {"description": "Требуются права администратора"},
    },
)
async def forward(
    file: UploadFile,
    loaded: Annotated[LoadedModel, Depends(get_loaded_model)],
    repository: Annotated[PredictionRepository, Depends(get_prediction_repository)],
) -> PredictionRead:
    image_name = file.filename
    if not image_name:
        raise HTTPException(status_code=422, detail="image name is required")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=422, detail="image is empty")

    image_md5 = hashlib.md5(image_bytes).hexdigest()
    existing = repository.get_by_image_md5(image_md5)
    if existing is not None:
        return PredictionRead.model_validate(existing)

    try:
        result = predict(loaded, image_bytes)
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status_code=422, detail="invalid image") from exc

    row = repository.save_prediction(
        PredictionCreate(
            image_name=image_name,
            image_md5=image_md5,
            model_name=result.model_name,
            label=result.label,
            product=result.product,
            state=result.state,
            confidence=result.confidence,
            needs_review=result.needs_review,
            latency_ms=result.latency_ms,
        )
    )
    return PredictionRead.model_validate(row)
