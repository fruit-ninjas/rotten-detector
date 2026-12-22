from sqlalchemy import select
from sqlalchemy.orm import Session

from rotten_detector.api.db.models import Prediction
from rotten_detector.api.schemas.prediction import PredictionCreate


class PredictionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_image_md5(self, image_md5: str) -> Prediction | None:
        statement = (
            select(Prediction)
            .where(Prediction.image_md5 == image_md5)
            .order_by(Prediction.created_at.desc(), Prediction.id.desc())
            .limit(1)
        )
        return self.session.scalars(statement).first()

    def save_prediction(self, data: PredictionCreate) -> Prediction:
        row = Prediction(
            image_name=data.image_name,
            image_md5=data.image_md5,
            model_name=data.model_name,
            label=data.label,
            product=data.product,
            state=data.state,
            confidence=data.confidence,
            needs_review=data.needs_review,
            latency_ms=data.latency_ms,
        )

        self.session.add(row)
        self.session.flush()
        self.session.refresh(row)

        return row
