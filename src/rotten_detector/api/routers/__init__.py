from rotten_detector.api.routers.forward import router as forward_router
from rotten_detector.api.routers.history import router as history_router
from rotten_detector.api.routers.info import router as info_router
from rotten_detector.api.routers.models import router as models_router

__all__ = ["forward_router", "history_router", "info_router", "models_router"]
