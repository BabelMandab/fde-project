import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def app():
    settings = Settings(
        database_url="sqlite://", bootstrap_api_key="test-key-alpha",
        demo_tenant_name="Tenant Alpha", webhook_max_skew_seconds=300, llm_provider="rules",
    )
    application = create_app(settings)
    with TestClient(application) as client:
        yield application, client


@pytest.fixture
def client(app):
    return app[1]


@pytest.fixture
def headers():
    return {"X-API-Key": "test-key-alpha"}
