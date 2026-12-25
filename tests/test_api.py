import hashlib
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import torch
from fastapi.testclient import TestClient


def test_info_describes_active_model(client: TestClient) -> None:
    model = client.app.state.model
    client.app.state.model = replace(model, name="alexnet")
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json()["description"]
    assert response.json()["active_model"] == "alexnet"


def test_list_models(client: TestClient) -> None:
    response = client.get("/models")
    assert response.status_code == 200
    payload = response.json()
    names = [item["name"] for item in payload["models"]]
    assert names == ["resnet18", "vgg11_bn", "alexnet"]
    loaded = {item["name"]: item["loaded"] for item in payload["models"]}
    assert loaded["resnet18"] is True
    assert loaded["vgg11_bn"] is False
    assert loaded["alexnet"] is False
    assert payload["active_model"] == "resnet18"
    assert response.headers["X-Request-ID"]


def test_list_models_keeps_request_id(client: TestClient) -> None:
    response = client.get("/models", headers={"X-Request-ID": "from-client"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "from-client"


def test_forward_saves_prediction(
    client: TestClient,
    fake_repository,
    image_bytes: bytes,
    admin_auth: dict[str, str],
) -> None:
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["image_name"] == "banana.jpg"
    assert payload["image_md5"] == hashlib.md5(image_bytes).hexdigest()
    assert payload["model_name"] == "resnet18"
    assert payload["label"] == "bananas_accepted"
    assert payload["product"] == "bananas"
    assert payload["state"] == "accepted"
    assert payload["needs_review"] is False
    assert payload["confidence"] >= 0.7
    assert payload["latency_ms"] >= 0
    assert payload["id"] == 1
    saved_rows = fake_repository.saved
    assert len(saved_rows) == 1
    saved = saved_rows[0]
    assert saved.image_name == payload["image_name"]
    assert saved.image_md5 == payload["image_md5"]
    assert saved.label == payload["label"]


def test_forward_returns_existing_md5(
    client: TestClient,
    fake_repository,
    image_bytes: bytes,
    admin_auth: dict[str, str],
) -> None:
    first = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=admin_auth,
    )
    second = client.post(
        "/forward",
        files={"file": ("other-name.jpg", image_bytes, "image/jpeg")},
        headers=admin_auth,
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["image_md5"] == first.json()["image_md5"]
    assert second.json()["image_name"] == "banana.jpg"
    assert len(fake_repository.saved) == 1


def test_forward_missing_file(client: TestClient, admin_auth: dict[str, str]) -> None:
    response = client.post("/forward", headers=admin_auth)
    assert response.status_code == 422


def test_forward_invalid_image(client: TestClient, admin_auth: dict[str, str]) -> None:
    response = client.post(
        "/forward",
        files={"file": ("broken.jpg", b"not-an-image", "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "invalid image"


def test_stats_counts_requests(client: TestClient) -> None:
    from rotten_detector.api.metrics import registry

    registry.reset()
    client.get("/models")
    client.get("/models")
    client.get("/nonexistent")
    response = client.get("/stats")
    assert response.status_code == 200
    endpoints = response.json()["endpoints"]
    assert endpoints["/models"]["count"] == 2
    assert endpoints["/nonexistent"]["count"] == 1
    for endpoint, stats in endpoints.items():
        if endpoint == "/stats":
            continue
        assert stats["p50_ms"] is not None
        assert stats["p50_ms"] <= stats["p95_ms"] <= stats["p99_ms"]


def test_forward_uses_custom_logits(
    client: TestClient,
    image_bytes: bytes,
    loaded_model_factory,
    class_names: list[str],
    admin_auth: dict[str, str],
) -> None:
    from rotten_detector.api.deps import get_loaded_model

    logits = torch.zeros(len(class_names))
    logits[class_names.index("tomato_declined")] = 30.0
    client.app.dependency_overrides[get_loaded_model] = lambda: loaded_model_factory(
        logits
    )
    try:
        response = client.post(
            "/forward",
            files={"file": ("tomato.jpg", image_bytes, "image/jpeg")},
            headers=admin_auth,
        )
    finally:
        del client.app.dependency_overrides[get_loaded_model]
    assert response.status_code == 200
    payload = response.json()
    assert payload["label"] == "tomato_declined"
    assert payload["product"] == "tomato"
    assert payload["state"] == "declined"
    assert payload["confidence"] >= 0.7
    assert payload["needs_review"] is False


def test_forward_low_confidence_needs_review(
    client: TestClient,
    image_bytes: bytes,
    loaded_model_factory,
    class_names: list[str],
    admin_auth: dict[str, str],
) -> None:
    from rotten_detector.api.deps import get_loaded_model

    logits = torch.zeros(len(class_names))
    client.app.dependency_overrides[get_loaded_model] = lambda: loaded_model_factory(
        logits
    )
    try:
        response = client.post(
            "/forward",
            files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
            headers=admin_auth,
        )
    finally:
        del client.app.dependency_overrides[get_loaded_model]
    assert response.status_code == 200
    payload = response.json()
    assert payload["confidence"] < 0.7
    assert payload["needs_review"] is True


def test_forward_no_filename(client: TestClient, admin_auth: dict[str, str]) -> None:
    # FastAPI отклоняет файл без имени ещё на этапе валидации UploadFile
    response = client.post(
        "/forward",
        files={"file": (None, b"whatever", "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any("file" in str(err.get("loc", [])) for err in errors)


def test_forward_empty_file(client: TestClient, admin_auth: dict[str, str]) -> None:
    response = client.post(
        "/forward",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "image is empty"


def test_forward_response_schema(
    client: TestClient,
    image_bytes: bytes,
    admin_auth: dict[str, str],
) -> None:
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {
        "id",
        "image_name",
        "image_md5",
        "created_at",
        "model_name",
        "label",
        "product",
        "state",
        "confidence",
        "needs_review",
        "latency_ms",
    }
    assert isinstance(payload["id"], int)
    assert isinstance(payload["created_at"], str)
    assert 0 <= payload["confidence"] <= 1
    assert payload["latency_ms"] >= 0


def test_forward_too_long_filename(
    client: TestClient,
    image_bytes: bytes,
    admin_auth: dict[str, str],
) -> None:
    response = client.post(
        "/forward",
        files={"file": ("x" * 600 + ".jpg", image_bytes, "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 422


def test_forward_empty_file_422_structure(
    client: TestClient,
    admin_auth: dict[str, str],
) -> None:
    response = client.post(
        "/forward",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
        headers=admin_auth,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "image is empty"


def test_forward_json_instead_of_multipart(
    client: TestClient,
    admin_auth: dict[str, str],
) -> None:
    response = client.post(
        "/forward",
        json={"file": "banana.jpg"},
        headers=admin_auth,
    )
    assert response.status_code == 422


def test_forward_unauthorized_takes_priority_over_validation(
    client: TestClient,
) -> None:
    # Нет ни токена, ни файла: сначала проверяются зависимости безопасности.
    response = client.post("/forward")
    assert response.status_code == 401


def test_history_returns_422_on_db_row_validation_error(
    client: TestClient,
    fake_repository,
) -> None:
    broken = SimpleNamespace(
        id=1,
        image_name="banana.jpg",
        image_md5="bad",
        created_at=datetime.now(UTC),
        model_name="resnet18",
        label="bananas_accepted",
        product="bananas",
        state="accepted",
        confidence="not-a-float",  # нарушает PredictionRead.confidence: float
        needs_review=False,
        latency_ms=10,
    )
    fake_repository.saved.append(broken)
    response = client.get("/history")
    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"][-1] == "confidence"
    assert error["type"] == "float_parsing"
