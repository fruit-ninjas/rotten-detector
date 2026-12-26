from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from rotten_detector.api.db.models import Base, Prediction
from rotten_detector.api.deps import get_prediction_repository, require_admin


@pytest.fixture
def history_client(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    # Exercise the real SQL queries and transaction boundaries on an isolated DB.
    engine = create_engine(f"sqlite:///{tmp_path / 'history.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine)
    monkeypatch.setattr(
        "rotten_detector.api.db.session.get_session_factory", lambda: factory
    )
    client.app.dependency_overrides.pop(get_prediction_repository)
    with factory.begin() as session:
        for row_id, product in enumerate(["peach", "tomato", "peach"], start=1):
            session.add(
                Prediction(
                    id=row_id,
                    created_at=datetime(2026, 1, 1, tzinfo=UTC),
                    image_name=f"{row_id}.jpg",
                    image_md5=f"{row_id:032x}",
                    model_name="resnet18",
                    label=f"{product}_accepted",
                    product=product,
                    state="accepted",
                    confidence=0.9,
                    needs_review=False,
                    latency_ms=10,
                )
            )
    try:
        yield client
    finally:
        engine.dispose()


def test_history_filters_before_pagination(history_client: TestClient) -> None:
    response = history_client.get("/history")
    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [3, 2, 1]

    page = history_client.get("/history?product=peach&limit=1&offset=1")
    assert page.status_code == 200
    assert page.json() == [response.json()[2]]
    assert history_client.get("/history?offset=3").json() == []
    assert history_client.get("/history?product=orange").json() == []


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1", "product=%20"])
def test_invalid_history_query(client: TestClient, query: str) -> None:
    response = client.get(f"/history?{query}")
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, list)
    error = detail[0]
    assert error["loc"][0] == "query"
    assert error["msg"]


def test_invalid_history_query_error_types(client: TestClient) -> None:
    cases = {
        "limit=0": "greater_than_equal",
        "limit=101": "less_than_equal",
        "offset=-1": "greater_than_equal",
    }
    for query, expected_type in cases.items():
        detail = client.get(f"/history?{query}").json()["detail"]
        assert detail[0]["type"] == expected_type, query

    blank = client.get("/history?product=%20").json()["detail"][0]
    assert blank["type"] == "string_too_short"
    assert blank["loc"] == ["query", "product"]


def test_delete_history_requires_admin(history_client: TestClient) -> None:
    assert history_client.delete("/history").status_code == 401
    assert len(history_client.get("/history").json()) == 3


def test_clear_history(history_client: TestClient, image_bytes: bytes) -> None:
    history_client.app.dependency_overrides[require_admin] = lambda: None
    assert history_client.delete("/history?product=peach").status_code == 400
    filtered = history_client.request("DELETE", "/history", json={"product": "peach"})
    assert filtered.status_code == 400
    assert len(history_client.get("/history").json()) == 3

    response = history_client.delete("/history")
    assert response.status_code == 204
    assert response.content == b""
    assert history_client.get("/history").json() == []
    assert history_client.delete("/history").status_code == 204

    saved = history_client.post(
        "/forward", files={"file": ("banana.jpg", image_bytes, "image/jpeg")}
    )
    assert saved.status_code == 200
    assert history_client.get("/history").json() == [saved.json()]


def test_clear_history_rolls_back_on_commit_error(
    history_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_commit(session: Session) -> None:
        raise SQLAlchemyError("commit failed")

    history_client.app.dependency_overrides[require_admin] = lambda: None
    with monkeypatch.context() as patch:
        patch.setattr(Session, "commit", fail_commit)
        response = history_client.delete("/history")
    assert response.status_code == 500
    assert len(history_client.get("/history").json()) == 3
