from rotten_detector.api.routers.auth import router as auth_router
from rotten_detector.api.routers.forward import router as forward_router
from rotten_detector.api.routers.health import router as health_router
from rotten_detector.api.routers.history import router as history_router
from rotten_detector.api.routers.info import router as info_router
from rotten_detector.api.routers.models import router as models_router
from rotten_detector.api.routers.stats import router as stats_router

__all__ = [
    "auth_router",
    "forward_router",
    "history_router",
    "info_router",
    "models_router",
    "stats_router",
    "health_router",
]
