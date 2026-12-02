from datetime import UTC, datetime, timedelta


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
