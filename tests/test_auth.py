from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User
from conftest import PASSWORD

PAYLOAD = {"name": "  Анна  ", "email": "anna@example.com", "password": PASSWORD}


def test_register(client):
    response = client.post("/api/auth/register", json=PAYLOAD)
    assert response.status_code == 201
    assert response.json().keys() == {"id", "name", "email", "created_at"}
    assert response.json()["name"] == "Анна"
    with Session(client.app.state.engine) as db:
        assert db.scalar(select(User.password_hash)).startswith("$argon2id$")


def test_duplicate_registration_is_case_insensitive(client, headers):
    assert client.post("/api/auth/register", json={**PAYLOAD, "email": "ANNA@example.com"}).status_code == 409


@pytest.mark.parametrize(("field", "value"), [
    ("email", "not-an-email"), ("password", "short"), ("name", "   "),
])
def test_invalid_registration(client, field, value):
    response = client.post("/api/auth/register", json={**PAYLOAD, field: value})
    assert response.status_code == 422
    assert value not in str([error.get("input") for error in response.json()["detail"]])


def test_login(client, headers):
    response = client.get("/api/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == PAYLOAD["email"]


def test_wrong_password(client, headers):
    response = client.post("/api/auth/login", json={"email": PAYLOAD["email"], "password": "WrongPassword"})
    assert response.status_code == 401


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_missing_or_invalid_token(client, headers):
    response = client.get("/api/tasks", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_expired_token(client, headers):
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(token, options={"verify_signature": False})
    claims["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    expired = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")
    response = client.get("/api/stats", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401


def test_update_profile_and_password(client, headers):
    base = "/api/users/me"
    assert client.patch(base, headers=headers, json={"name": "Мария"}).json()["name"] == "Мария"
    password_data = {"current_password": "wrong", "new_password": "OtherPassword1"}
    assert client.post(base + "/password", headers=headers, json=password_data).status_code == 403
    password_data["current_password"] = PASSWORD
    updated = client.post(base + "/password", headers=headers, json=password_data)
    assert updated.status_code == 200
    assert client.get(base, headers=headers).status_code == 401
    new_headers = {"Authorization": "Bearer " + updated.json()["access_token"]}
    assert client.get(base, headers=new_headers).json()["name"] == "Мария"
    assert client.post("/api/auth/login", json={"email": PAYLOAD["email"], "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={
        "email": PAYLOAD["email"], "password": password_data["new_password"],
    }).status_code == 200
