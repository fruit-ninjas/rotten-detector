import jwt
import pytest
from fastapi.testclient import TestClient

ADMIN = ("admin", "admin-secret")
VIEWER = ("viewer", "viewer-secret")
JWT_SECRET = "test-secret" * 3


def get_token(client: TestClient, login: str, password: str) -> str:
    response = client.post("/auth/token", json={"login": login, "password": password})
    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    return payload["access_token"]


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_token_for_admin(client: TestClient) -> None:
    token = get_token(client, *ADMIN)
    claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    assert claims["sub"] == "admin"
    assert claims["role"] == "admin"
    assert claims["exp"] > claims["iat"]


def test_token_for_viewer(client: TestClient) -> None:
    token = get_token(client, *VIEWER)
    claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    assert claims["role"] == "viewer"


@pytest.mark.parametrize(
    ("login", "password"),
    [
        ADMIN,
        VIEWER,
    ],
)
def test_token_wrong_password(client: TestClient, login: str, password: str) -> None:
    response = client.post(
        "/auth/token", json={"login": login, "password": password + "x"}
    )
    assert response.status_code == 401


def test_token_unknown_user(client: TestClient) -> None:
    response = client.post("/auth/token", json={"login": "ghost", "password": "x"})
    assert response.status_code == 401


def test_forward_requires_admin(client: TestClient, image_bytes: bytes) -> None:
    response = client.post(
        "/forward", files={"file": ("banana.jpg", image_bytes, "image/jpeg")}
    )
    assert response.status_code == 401

    viewer_token = get_token(client, *VIEWER)
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=headers(viewer_token),
    )
    assert response.status_code == 403

    admin_token = get_token(client, *ADMIN)
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=headers(admin_token),
    )
    assert response.status_code == 200


def test_delete_history_requires_admin(client: TestClient) -> None:
    assert client.delete("/history").status_code == 401

    viewer_token = get_token(client, *VIEWER)
    response = client.delete("/history", headers=headers(viewer_token))
    assert response.status_code == 403


def test_read_endpoints_open_for_viewer(client: TestClient) -> None:
    viewer_token = get_token(client, *VIEWER)
    auth = headers(viewer_token)
    assert client.get("/history", headers=auth).status_code == 200
    assert client.get("/stats", headers=auth).status_code == 200
    assert client.get("/models", headers=auth).status_code == 200
    assert client.get("/info", headers=auth).status_code == 200
    assert client.get("/health", headers=auth).status_code == 200


def test_garbage_token(client: TestClient) -> None:
    response = client.delete("/history", headers=headers("not-a-jwt"))
    assert response.status_code == 401


def test_tampered_token(client: TestClient) -> None:
    token = get_token(client, *ADMIN)
    token = token[:-3] + "abc"
    response = client.delete("/history", headers=headers(token))
    assert response.status_code == 401


def test_expired_token(client: TestClient) -> None:
    expired = jwt.encode(
        {"sub": "admin", "role": "admin", "iat": 0, "exp": 0},
        JWT_SECRET,
        algorithm="HS256",
    )
    response = client.delete("/history", headers=headers(expired))
    assert response.status_code == 401


def test_token_missing_fields(client: TestClient) -> None:
    assert client.post("/auth/token", json={}).status_code == 422
    assert client.post("/auth/token", json={"login": "admin"}).status_code == 422
    missing_password = client.post("/auth/token", json={"password": "admin-secret"})
    assert missing_password.status_code == 422


def test_token_wrong_types(client: TestClient) -> None:
    response = client.post("/auth/token", json={"login": 123, "password": True})
    assert response.status_code == 422


def test_forward_garbage_token(client: TestClient, image_bytes: bytes) -> None:
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=headers("not-a-jwt"),
    )
    assert response.status_code == 401


def test_forward_expired_token(client: TestClient, image_bytes: bytes) -> None:
    expired = jwt.encode(
        {"sub": "admin", "role": "admin", "iat": 0, "exp": 0},
        JWT_SECRET,
        algorithm="HS256",
    )
    response = client.post(
        "/forward",
        files={"file": ("banana.jpg", image_bytes, "image/jpeg")},
        headers=headers(expired),
    )
    assert response.status_code == 401


def test_token_unknown_sub(client: TestClient) -> None:
    forged = jwt.encode(
        {"sub": "ghost", "role": "admin", "exp": 2**31},
        JWT_SECRET,
        algorithm="HS256",
    )
    response = client.delete("/history", headers=headers(forged))
    assert response.status_code == 401


def test_token_role_mismatch(client: TestClient) -> None:
    forged = jwt.encode(
        {"sub": "admin", "role": "viewer", "exp": 2**31},
        JWT_SECRET,
        algorithm="HS256",
    )
    response = client.delete("/history", headers=headers(forged))
    assert response.status_code == 401


def test_token_422_error_structure(client: TestClient) -> None:
    response = client.post("/auth/token", json={})
    assert response.status_code == 422
    errors = response.json()["detail"]
    fields = {err["loc"][1] for err in errors}
    assert fields == {"login", "password"}
    for err in errors:
        assert err["type"] == "missing"
        assert err["loc"][0] == "body"
        assert err["msg"] == "Field required"
