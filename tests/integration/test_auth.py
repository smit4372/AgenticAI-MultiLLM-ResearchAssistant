from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select

from app.db.models import User
from app.security.tokens import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
)

TEST_SECRET = "b" * 64
EMAIL = "auth@example.com"
PASSWORD = "TestPassword123!"


@pytest.fixture(autouse=True)
def jwt_settings(monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        TEST_SECRET,
    )

    monkeypatch.setenv(
        "JWT_ACCESS_TOKEN_MINUTES",
        "30",
    )


@pytest.fixture
def registered_user(anonymous_client):
    response = anonymous_client.post(
        "/api/v1/auth/register",
        json={
            "email": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201

    return response.json()


def test_register_user(
    registered_user,
    session_factory,
):
    assert registered_user["email"] == EMAIL
    assert "password" not in registered_user
    assert "password_hash" not in registered_user

    with session_factory() as session:
        user = session.scalar(select(User).where(User.email == EMAIL))

        assert user is not None
        assert user.password_hash != PASSWORD
        assert user.password_hash.startswith("$argon2id$")


def test_duplicate_registration(
    anonymous_client,
    registered_user,
):
    response = anonymous_client.post(
        "/api/v1/auth/register",
        json={
            "email": EMAIL.upper(),
            "password": PASSWORD,
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "invalid-email",
            "password": PASSWORD,
        },
        {
            "email": EMAIL,
            "password": "short",
        },
        {
            "email": EMAIL,
            "password": "x" * 129,
        },
    ],
)
def test_invalid_registration(
    anonymous_client,
    payload,
):
    response = anonymous_client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert response.status_code == 422


def test_login_and_get_me(
    anonymous_client,
    registered_user,
):
    login = anonymous_client.post(
        "/api/v1/auth/login",
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == (registered_user["id"])


@pytest.mark.parametrize(
    ("email", "password"),
    [
        (EMAIL, "IncorrectPassword123!"),
        ("unknown@example.com", PASSWORD),
    ],
)
def test_invalid_credentials(
    anonymous_client,
    registered_user,
    email,
    password,
):
    response = anonymous_client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": password,
        },
    )

    assert response.status_code == 401


def test_missing_token(anonymous_client):
    response = anonymous_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_invalid_token(anonymous_client):
    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_expired_token(
    anonymous_client,
    registered_user,
):
    now = datetime.now(UTC)

    token = jwt.encode(
        {
            "sub": registered_user["id"],
            "iat": now - timedelta(hours=2),
            "exp": now - timedelta(hours=1),
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
        },
        TEST_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_token_for_unknown_user(
    anonymous_client,
):
    now = datetime.now(UTC)

    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "iat": now,
            "exp": now + timedelta(minutes=30),
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
        },
        TEST_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_registration_rate_limited(
    anonymous_client,
    mock_rate_limit_redis,
):
    mock_rate_limit_redis.eval.return_value = [6, 100]

    response = anonymous_client.post(
        "/api/v1/auth/register",
        json={
            "email": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "100"


def test_login_rate_limited(
    anonymous_client,
    mock_rate_limit_redis,
):
    mock_rate_limit_redis.eval.return_value = [11, 30]

    response = anonymous_client.post(
        "/api/v1/auth/login",
        data={
            "username": EMAIL,
            "password": PASSWORD,
        },
    )

    assert response.status_code == 429
