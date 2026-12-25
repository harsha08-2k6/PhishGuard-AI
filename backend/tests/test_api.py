"""Integration tests for FastAPI endpoints and SQLAlchemy CRUD."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use an isolated SQLite test database before importing app
TEST_DB_PATH = Path(__file__).parent / "test_hackathon.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["LLM_PROVIDER"] = "mock"

from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def test_health_endpoint(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"
    assert body["data"]["database"] == "connected"


def test_demo_get_and_post(client: TestClient):
    get_res = client.get("/api/v1/demo")
    assert get_res.status_code == 200
    assert get_res.json()["success"] is True

    echo_res = client.post("/api/v1/demo", json={"prompt": "hello hackathon", "mode": "echo"})
    assert echo_res.status_code == 200
    assert "hello hackathon" in echo_res.json()["data"]["output"]

    llm_res = client.post("/api/v1/demo", json={"prompt": "Summarize readiness", "mode": "llm"})
    assert llm_res.status_code == 200
    assert llm_res.json()["data"]["provider"] == "mock"


def test_records_crud_lifecycle(client: TestClient):
    # Create
    create_res = client.post(
        "/api/v1/records",
        json={
            "title": "Test Record",
            "category": "testing",
            "status": "active",
            "content": "Created during pytest run.",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()["data"]
    record_id = created["id"]
    assert created["title"] == "Test Record"

    # List
    list_res = client.get("/api/v1/records")
    assert list_res.status_code == 200
    ids = [item["id"] for item in list_res.json()["data"]]
    assert record_id in ids

    # Update
    update_res = client.put(
        f"/api/v1/records/{record_id}",
        json={"status": "completed", "title": "Updated Test Record"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["data"]["status"] == "completed"
    assert update_res.json()["data"]["title"] == "Updated Test Record"

    # Delete
    del_res = client.delete(f"/api/v1/records/{record_id}")
    assert del_res.status_code == 200
    assert del_res.json()["data"]["deleted_id"] == record_id

    # Verify 404 on deleted record
    missing_res = client.put(f"/api/v1/records/{record_id}", json={"title": "Nope"})
    assert missing_res.status_code == 404
    assert missing_res.json()["success"] is False
