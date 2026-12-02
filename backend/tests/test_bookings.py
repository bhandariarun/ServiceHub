import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.models.booking import Status
from app.services.booking_rules import can_transition

from .helpers import create_booking, create_service, login, register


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
