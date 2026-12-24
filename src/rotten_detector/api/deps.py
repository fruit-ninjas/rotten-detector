from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.db.session import get_session
from rotten_detector.api.ml import LoadedModel


def get_prediction_repository(
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> PredictionRepository:
    return PredictionRepository(session)


def get_loaded_model(request: Request) -> LoadedModel:
    return cast(LoadedModel, request.app.state.model)


def require_admin() -> None:
    # Keep deletion closed until the JWT dependency is connected.
    raise HTTPException(
        status_code=401,
        detail="Admin authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )
