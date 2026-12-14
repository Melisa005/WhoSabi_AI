
import pytest

@pytest.fixture(autouse=True)
def configure_test_api_key(monkeypatch):
    monkeypatch.setenv(
        "SERVICE_API_KEY",
        "whosabi-test-key-not-for-production"
    )
