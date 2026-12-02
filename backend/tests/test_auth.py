from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import update

from app.core.config import settings
from app.core.security import AUDIENCE, ISSUER, decode_user_id
from app.models import RefreshSession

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


def test_refresh_rotates_and_logout_revokes(client):
    login = client.post("/api/auth/login", json={
        "email": "admin@example.com", "password": "test-password",
    })
    assert login.status_code == 200
    assert login.headers["cache-control"] == "no-store"
    original = login.json()
    refresh_url = "/api/auth/refresh"
    payload = {"refresh_token": original["refresh_token"]}

    assert client.get("/api/auth/me", headers={
        "Authorization": f"Bearer {original['refresh_token']}",
    }).status_code == 401
    renewed = client.post(refresh_url, json=payload)
    assert renewed.status_code == 200
    assert renewed.headers["cache-control"] == "no-store"
    replacement = renewed.json()
    assert decode_user_id(replacement["access_token"]) == decode_user_id(original["access_token"])
    assert replacement["refresh_token"] != payload["refresh_token"]
    assert client.post(refresh_url, json=payload).status_code == 401

    payload = {"refresh_token": replacement["refresh_token"]}
    assert client.post("/api/auth/logout", json=payload).status_code == 204
    assert client.post("/api/auth/logout", json=payload).status_code == 204
    assert client.post(refresh_url, json=payload).status_code == 401


def test_expired_refresh_token(client):
    login = client.post("/api/auth/login", json={
        "email": "admin@example.com", "password": "test-password",
    })
    assert login.status_code == 200

    async def expire_session():
        async with client.app.state.sessions.begin() as db:
            await db.execute(update(RefreshSession).values(expires_at=datetime.now(UTC) - timedelta(days=1)))

    client.portal.call(expire_session)
    assert client.post("/api/auth/refresh", json={
        "refresh_token": login.json()["refresh_token"],
    }).status_code == 401
