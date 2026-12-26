from fastapi import APIRouter

from rotten_detector.api.metrics import registry
from rotten_detector.api.schemas.stats import EndpointStats, StatsResponse

router = APIRouter()


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Статистика запросов",
    description=(
        "Возвращает число вызовов и квантили времени ответа p50, p95 и p99 "
        "по каждому маршруту. После перезапуска сервиса счётчики обнуляются."
    ),
)
def get_stats() -> StatsResponse:
    snapshot = registry.snapshot()
    return StatsResponse(
        endpoints={
            endpoint: EndpointStats.model_validate(stats)
            for endpoint, stats in snapshot.items()
        }
    )
