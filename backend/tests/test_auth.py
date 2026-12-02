from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import settings
from app.core.security import AUDIENCE, ISSUER

from .helpers import register


def test_registration_and_profile(client):
    customer = register(client, "owner@example.com")
    assert client.get("/api/auth/me", headers=customer).json()["role"] == "CUSTOMER"
    assert client.post("/api/auth/register", json={
        "name": "Duplicate", "email": "OWNER@example.com", "password": "test-password",
    }).status_code == 409
    assert client.post("/api/auth/register", json={
        "name": "Invalid", "email": "invalid@example.com", "password": "test-password", "role": "ADMIN",
    }).status_code == 422


def test_expired_token(client):
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": "1", "iat": now - timedelta(hours=1), "exp": now - timedelta(seconds=1),
         "iss": ISSUER, "aud": AUDIENCE},
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
