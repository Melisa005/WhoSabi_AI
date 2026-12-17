
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)

ENDPOINT = "/api/v1/profiles/generate"

VALID_KEY = "whosabi-test-key-not-for-production"


def test_missing_api_key():
    response = client.post(
        ENDPOINT,
        json={}
    )

    assert response.status_code == 401


def test_invalid_api_key():
    response = client.post(
        ENDPOINT,
        json={},
        headers={"X-API-Key": "wrong-key"}
    )

    assert response.status_code == 401


def test_valid_api_key_reaches_validation():
    response = client.post(
        ENDPOINT,
        json={},
        headers={"X-API-Key": VALID_KEY}
    )

    # Authentication succeeded.
    # Request body is invalid, so FastAPI returns 422.
    assert response.status_code == 422


def test_health_endpoint_does_not_require_key():
    response = client.get("/health")

    assert response.status_code == 200
