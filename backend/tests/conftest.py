"""Shared test setup: an in-memory database, a test client and a fake model."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers the tables)
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services import interview_service

PASSWORD = "correct-horse-battery"


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    # No "with": we skip the startup step so the real database file is never created.
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture()
def make_headers(client):
    """Registers a user and returns the Authorization header for them."""

    def _make(email: str):
        response = client.post(
            "/auth/register",
            json={"email": email, "password": PASSWORD, "full_name": "Test User"},
        )
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _make


@pytest.fixture()
def auth_headers(make_headers):
    return make_headers("student@example.com")


@pytest.fixture()
def fake_llm(monkeypatch):
    """Replaces the real model with a function that returns a fixed reply."""

    def _set(reply: str, counter: dict | None = None):
        def fake_generate(messages, max_new_tokens=300, temperature=0.7):
            if counter is not None:
                counter["calls"] += 1
            return reply

        monkeypatch.setattr(interview_service.llm_service, "generate", fake_generate)

    return _set