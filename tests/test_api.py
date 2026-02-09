"""
Example test file for Reddit Analyzer API

Run with: pytest tests/
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_create_profile_invalid_username():
    """Test profile creation with invalid username"""
    response = client.post(
        "/api/v1/profile",
        json={"username": ""}
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_get_nonexistent_task():
    """Test getting status of non-existent task"""
    response = client.get("/api/v1/profile/nonexistent-task-id")
    assert response.status_code == 404


def test_get_nonexistent_user():
    """Test getting profile of non-existent user"""
    response = client.get("/api/v1/user/nonexistentuser123456")
    assert response.status_code == 404


# Integration tests (require database and services)
@pytest.mark.integration
def test_create_profile_success():
    """Test successful profile creation (requires services running)"""
    response = client.post(
        "/api/v1/profile",
        json={"username": "test_user"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["username"] == "test_user"
    assert data["status"] in ["pending", "completed"]
