"""Tests for register, login and tokens."""

from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings

PASSWORD = "correct-horse-battery"


def register(client, email="student@example.com", password=PASSWORD, name="Student One"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": name},
    )


def test_register_and_me(client):
    response = register(client, email="Student@Example.com", name="  Student One ")
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "student@example.com"
    assert body["user"]["full_name"] == "Student One"
    assert "hashed_password" not in body["user"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"


def test_register_duplicate_email_ignores_case(client):
    assert register(client).status_code == 201
    assert register(client, email="STUDENT@example.com").status_code == 409


def test_register_rejects_short_password(client):
    assert register(client, password="short").status_code == 422


def test_login_success(client):
    register(client)
    response = client.post("/auth/login", json={"email": "student@example.com", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_wrong_password(client):
    register(client)
    response = client.post("/auth/login", json={"email": "student@example.com", "password": "wrong-password"})
    assert response.status_code == 401


def test_login_unknown_email_gives_same_error(client):
    register(client)
    wrong = client.post("/auth/login", json={"email": "student@example.com", "password": "wrong-password"})
    unknown = client.post("/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert unknown.status_code == 401
    assert unknown.json()["detail"] == wrong.json()["detail"]


def test_me_without_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_garbage_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_me_with_expired_token(client):
    register(client)
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        get_settings().secret_key,
        algorithm="HS256",
    )
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401