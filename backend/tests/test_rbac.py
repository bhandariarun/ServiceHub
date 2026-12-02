from .helpers import create_booking, create_service, login, register


def test_protected_routes_and_roles(client):
    customer = register(client, "owner@example.com")
    assert client.get("/api/admin/users", headers=customer).status_code == 403
    assert client.get("/api/bookings").status_code == 401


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
