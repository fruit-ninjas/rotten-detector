from fastapi import APIRouter

from rotten_detector.api.metrics import registry
from rotten_detector.api.schemas.stats import EndpointStats, StatsResponse

router = APIRouter()


@router.get("/stats", summary="Статистика запросов", response_model=StatsResponse)
def get_stats() -> StatsResponse:
    snapshot = registry.snapshot()
    return StatsResponse(
        endpoints={
            endpoint: EndpointStats.model_validate(stats)
            for endpoint, stats in snapshot.items()
        }
    )
