
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def register_user(client):
    return client.post(
        "/api/auth/register",
        json={
            "email": "authtest@example.com",
            "full_name": "Auth Test User",
            "password": "TestPass123",
            "role": "customer",
        },
    )


def test_register_user(client):
    response = register_user(client)

    assert response.status_code == 201
    assert response.json()["email"] == "authtest@example.com"
    assert response.json()["full_name"] == "Auth Test User"


def test_duplicate_registration(client):
    first = register_user(client)
    second = register_user(client)

    assert first.status_code == 201
    assert second.status_code == 409


def test_login_success_and_invalid_password(client):
    register_user(client)

    success = client.post(
        "/api/auth/login",
        json={
            "email": "authtest@example.com",
            "password": "TestPass123",
        },
    )

    assert success.status_code == 200
    assert "access_token" in success.json()
    assert success.json()["token_type"] == "bearer"

    failure = client.post(
        "/api/auth/login",
        json={
            "email": "authtest@example.com",
            "password": "WrongPass123",
        },
    )

    assert failure.status_code == 401


def test_profile_authentication(client):
    unauthorized = client.get("/api/auth/me")
    assert unauthorized.status_code == 401

    register_user(client)

    login = client.post(
        "/api/auth/login",
        json={
            "email": "authtest@example.com",
            "password": "TestPass123",
        },
    )

    token = login.json()["access_token"]

    profile = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert profile.status_code == 200
    assert profile.json()["email"] == "authtest@example.com"
