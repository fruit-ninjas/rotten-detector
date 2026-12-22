import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from rotten_detector.api.config import initialize_settings
from rotten_detector.api.middleware import RequestIdMiddleware
from rotten_detector.api.ml import load_model
from rotten_detector.api.routers import forward_router, models_router

logger = logging.getLogger("rotten_detector")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = initialize_settings()
    logger.info("Initialize the rotten service...")
    app.state.model = load_model(settings)
    yield
    logger.info("Service stiopped")


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO)
    app = FastAPI(title="Rotten detector", lifespan=lifespan)
    app.add_middleware(RequestIdMiddleware)
    app.include_router(models_router)
    app.include_router(forward_router)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.errors()})

    @app.exception_handler(ValidationError)
    async def invalid_data(_request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": exc.errors()})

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
