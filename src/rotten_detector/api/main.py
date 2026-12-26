import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from rotten_detector.api.config import initialize_settings
from rotten_detector.api.logging import setup_logging
from rotten_detector.api.middleware import AccessLogMiddleware, RequestIdMiddleware
from rotten_detector.api.ml import load_model
from rotten_detector.api.routers import (
    auth_router,
    forward_router,
    health_router,
    history_router,
    info_router,
    models_router,
    stats_router,
)

logger = logging.getLogger("rotten_detector")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = initialize_settings()
    logger.info("Initialize the rotten service...")
    app.state.model = load_model(settings)
    yield
    logger.info("Service stiopped")


def create_app() -> FastAPI:
    setup_logging()
    app = FastAPI(title="Rotten detector", lifespan=lifespan)
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(auth_router)
    app.include_router(models_router)
    app.include_router(forward_router)
    app.include_router(info_router)
    app.include_router(history_router)
    app.include_router(stats_router)
    app.include_router(health_router)

    @app.exception_handler(ValidationError)
    async def invalid_data(_request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.errors()})

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("database error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "database error"})

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "internal error"})

    return app


app = create_app()
