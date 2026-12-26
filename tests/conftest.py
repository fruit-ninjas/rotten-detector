from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from io import BytesIO
from typing import Any

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image
from torch import nn

from rotten_detector.api.config import initialize_settings
from rotten_detector.api.deps import get_prediction_repository
from rotten_detector.api.main import create_app
from rotten_detector.api.ml.loader import LoadedModel
from rotten_detector.api.schemas.prediction import PredictionCreate

CLASSES = [
    "bananas_accepted",
    "bananas_declined",
    "blueberry_accepted",
    "blueberry_declined",
    "cucumber_accepted",
    "cucumber_declined",
    "extra",
    "orange_accepted",
    "orange_declined",
    "paper_accepted",
    "paper_declined",
    "peach_accepted",
    "peach_declined",
    "tomato_accepted",
    "tomato_declined",
    "zukkini_accepted",
    "zukkini_declined",
]


class FixedLogitsModel(nn.Module):
    def __init__(self, logits: torch.Tensor) -> None:
        super().__init__()
        self.register_buffer("logits", logits)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.logits.unsqueeze(0).expand(inputs.shape[0], -1)


class SavedPrediction:
    def __init__(self, data: PredictionCreate, row_id: int) -> None:
        self.id = row_id
        self.image_name = data.image_name
        self.image_md5 = data.image_md5
        self.created_at = datetime.now(UTC)
        self.model_name = data.model_name
        self.label = data.label
        self.product = data.product
        self.state = data.state
        self.confidence = data.confidence
        self.needs_review = data.needs_review
        self.latency_ms = data.latency_ms


class FakePredictionRepository:
    def __init__(self) -> None:
        self.saved: list[SavedPrediction] = []

    def get_by_image_md5(self, image_md5: str) -> SavedPrediction | None:
        matches = [row for row in self.saved if row.image_md5 == image_md5]
        if not matches:
            return None
        return max(matches, key=lambda row: (row.created_at, row.id))

    def save_prediction(self, data: PredictionCreate) -> SavedPrediction:
        row = SavedPrediction(data, row_id=len(self.saved) + 1)
        self.saved.append(row)
        return row

    def list_predictions(
        self,
        limit: int,
        offset: int,
        product: str | None = None,
    ) -> list[SavedPrediction]:
        rows = [row for row in reversed(self.saved) if product in (None, row.product)]
        return rows[offset : offset + limit]

    def clear_history(self) -> None:
        self.saved.clear()

    def ping(self) -> bool:
        return True


def make_loaded_model(logits: torch.Tensor | None = None) -> LoadedModel:
    # create a fake model with logits[0] = 12
    if logits is None:
        values = torch.zeros(len(CLASSES))
        values[0] = 12.0
        logits = values

    model = FixedLogitsModel(logits)
    model.eval()

    return LoadedModel(
        name="resnet18",
        model=model,
        classes=CLASSES,
        device=torch.device("cpu"),
    )


def jpeg_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (32, 32), color=(0, 128, 0)).save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.fixture
def class_names() -> list[str]:
    return CLASSES


@pytest.fixture
def image_bytes() -> bytes:
    return jpeg_bytes()


@pytest.fixture
def loaded_model_factory() -> Callable[[torch.Tensor | None], LoadedModel]:
    return make_loaded_model


@pytest.fixture
def fake_repository() -> FakePredictionRepository:
    return FakePredictionRepository()


@pytest.fixture
def admin_auth(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/auth/token",
        json={"login": "admin", "password": "admin-secret"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch,
    fake_repository: FakePredictionRepository,
) -> Iterator[TestClient]:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://test:test@localhost:5432/test",
    )
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-secret")
    monkeypatch.setenv("VIEWER_USERNAME", "viewer")
    monkeypatch.setenv("VIEWER_PASSWORD", "viewer-secret")
    monkeypatch.setenv("JWT_SECRET", "test-secret" * 3)
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "5")
    initialize_settings.cache_clear()

    def fake_load_model(_settings: Any) -> LoadedModel:
        return make_loaded_model()

    monkeypatch.setattr("rotten_detector.api.main.load_model", fake_load_model)
    app = create_app()

    app.dependency_overrides[get_prediction_repository] = lambda: fake_repository

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    initialize_settings.cache_clear()
