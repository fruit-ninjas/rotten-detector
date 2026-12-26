from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.deps import get_prediction_repository, require_admin  # noqa: F401
from rotten_detector.api.schemas.prediction import HistoryQuery, PredictionRead

router = APIRouter()


@router.get(
    "/history",
    summary="История предсказаний от новых к старым",
    description=(
        "Возвращает сохранённые предсказания. Можно ограничить страницу через "
        "limit и offset и отфильтровать по product, например tomato."
    ),
    responses={
        422: {"description": "Некорректные параметры limit, offset или product"}
    },
)
def get_history(
    query: Annotated[HistoryQuery, Query()],
    repository: Annotated[PredictionRepository, Depends(get_prediction_repository)],
) -> list[PredictionRead]:
    rows = repository.list_predictions(
        limit=query.limit, offset=query.offset, product=query.product
    )
    return [PredictionRead.model_validate(row) for row in rows]


async def reject_delete_filters(request: Request) -> None:
    # A filtered request must never become a full history wipe.
    if request.query_params or await request.body():
        raise HTTPException(status_code=400, detail="History deletion takes no filters")


@router.delete(
    "/history",
    status_code=204,
    dependencies=[Depends(require_admin), Depends(reject_delete_filters)],
    summary="Очистить всю историю предсказаний (только для администратора)",
    description=(
        "Удаляет все записи истории. Нужен Bearer токен администратора. "
        "Параметры и тело запроса передавать нельзя."
    ),
    responses={
        400: {"description": "Для очистки передайте запрос без параметров и тела"},
        401: {"description": "Требуется авторизация"},
        403: {"description": "Требуются права администратора"},
    },
)
def clear_history(
    repository: Annotated[PredictionRepository, Depends(get_prediction_repository)],
) -> None:
    repository.clear_history()
