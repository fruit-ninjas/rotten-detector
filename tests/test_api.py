import hashlib
from dataclasses import replace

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
) -> None:
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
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
) -> None:
    first = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
    )
    second = client.post(
        "/forward",
        files={"file": ("other-name.jpg", image_bytes, "image/jpeg")},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["image_md5"] == first.json()["image_md5"]
    assert second.json()["image_name"] == "banana.jpg"
    assert len(fake_repository.saved) == 1


def test_forward_missing_file(client: TestClient) -> None:
    response = client.post("/forward")
    assert response.status_code == 422


def test_forward_invalid_image(client: TestClient) -> None:
    response = client.post(
        "/forward",
        files={"file": ("broken.jpg", b"not-an-image", "image/jpeg")},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "invalid image"
