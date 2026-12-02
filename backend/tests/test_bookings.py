from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
import os
from threading import Barrier

import jwt
import pytest

from app.booking_rules import can_transition
from app.config import settings
from app.models import Status
from app.security import AUDIENCE, ISSUER


def login(client, email):
    response = client.post("/api/auth/login", json={"email": email, "password": "test-password"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def register(client, email):
    response = client.post("/api/auth/register", json={
        "name": "Customer", "email": email, "password": "test-password",
    })
    assert response.status_code == 201, response.text
    assert response.json()["role"] == "CUSTOMER"
    assert "password_hash" not in response.json()
    return login(client, email)


def create_service(client, admin):
    payload = {"name": "Window cleaning", "category": "Cleaning",
               "description": "Wash windows and frames", "price": "32.50"}
    response = client.post("/api/services", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()["id"], payload


def create_booking(client, customer, service_id):
    response = client.post("/api/bookings", headers=customer, json={
        "service_id": service_id,
        "scheduled_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        "details": "Please use the side entrance",
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_authentication_and_role_checks(client):
    customer = register(client, "owner@example.com")
    assert client.get("/api/auth/me", headers=customer).json()["role"] == "CUSTOMER"
    assert client.get("/api/admin/users", headers=customer).status_code == 403
    assert client.get("/api/bookings").status_code == 401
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


def test_booking_ownership_and_price_snapshot(client):
    admin = login(client, "admin@example.com")
    owner = register(client, "owner@example.com")
    other = register(client, "other@example.com")
    service_id, payload = create_service(client, admin)
    booking_id = create_booking(client, owner, service_id)
    booking_path = f"/api/bookings/{booking_id}"
    assert client.get(booking_path, headers=other).status_code == 404
    assert client.post(f"{booking_path}/cancel", headers=other).status_code == 404
    assert client.get("/api/bookings", headers=other).json()["total"] == 0
    assert client.put(f"/api/services/{service_id}", headers=admin, json={**payload, "price": "44.50"}).status_code == 200
    assert client.delete(f"/api/services/{service_id}", headers=admin).status_code == 204
    assert client.get(f"/api/services/{service_id}").status_code == 404
    history = client.get(booking_path, headers=owner).json()
    assert history["price"] == "32.50"
    assert history["service"]["price"] == "44.50"
    assert client.post(f"{booking_path}/cancel", headers=owner).json()["status"] == "CANCELLED"


def test_admin_lifecycle_and_filters(client):
    admin = login(client, "admin@example.com")
    owner = register(client, "owner@example.com")
    service_id, _ = create_service(client, admin)
    booking_id = create_booking(client, owner, service_id)
    path = f"/api/admin/bookings/{booking_id}/status"

    def change(status):
        return client.patch(path, headers=admin, json={"status": status})

    assert change("COMPLETED").status_code == 409
    assert change("CONFIRMED").status_code == 200
    result = client.get("/api/admin/bookings?status=CONFIRMED&page_size=1", headers=admin)
    assert result.json()["total"] == 1
    assert result.json()["items"][0]["id"] == booking_id
    assert change("IN_PROGRESS").status_code == 200
    assert client.post(f"/api/bookings/{booking_id}/cancel", headers=owner).status_code == 409
    assert change("COMPLETED").status_code == 200
    assert change("CONFIRMED").status_code == 409


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Requires PostgreSQL row locks")
def test_concurrent_confirmations(client):
    admin = login(client, "admin@example.com")
    owner = register(client, "owner@example.com")
    service_id, _ = create_service(client, admin)
    booking_id = create_booking(client, owner, service_id)
    path = f"/api/admin/bookings/{booking_id}/status"
    ready = Barrier(2, timeout=5)

    def confirm(_):
        ready.wait()
        return client.patch(path, headers=admin, json={"status": "CONFIRMED"}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(confirm, range(2))) == [200, 409]


@pytest.mark.parametrize(("current", "allowed"), [
    (Status.PENDING, {Status.CONFIRMED, Status.CANCELLED}),
    (Status.CONFIRMED, {Status.IN_PROGRESS, Status.CANCELLED}),
    (Status.IN_PROGRESS, {Status.COMPLETED}),
    (Status.COMPLETED, set()),
    (Status.CANCELLED, set()),
])
def test_transition_matrix(current, allowed):
    assert {target for target in Status if can_transition(current, target)} == allowed
