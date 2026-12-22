from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from rotten_detector.api.db.repository import PredictionRepository
from rotten_detector.api.db.session import get_session


def get_prediction_repository(
    session: Annotated[Session, Depends(get_session)],
) -> PredictionRepository:
    return PredictionRepository(session)
