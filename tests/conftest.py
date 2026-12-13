import pytest
from fastapi.testclient import TestClient

from app.main import create_app

PASSWORD = "StrongPassword42"


def register_and_login(client, email="anna@example.com"):
    response = client.post("/api/auth/register", json={
        "name": "Анна", "email": email, "password": PASSWORD,
    })
    assert response.status_code == 201
    token = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert token.status_code == 200
    return {"Authorization": f"Bearer {token.json()['access_token']}"}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "test.db")) as test_client:
        yield test_client


@pytest.fixture
def headers(client):
    return register_and_login(client)


@pytest.fixture
def other_headers(client):
    return register_and_login(client, "other@example.com")


@pytest.fixture
def task(client, headers):
    response = client.post("/api/tasks", headers=headers, json={"title": "Подготовить отчёт"})
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def category(client, headers):
    response = client.post("/api/categories", headers=headers, json={"name": "Учёба", "color": "#6957D5"})
    assert response.status_code == 201
    return response.json()
