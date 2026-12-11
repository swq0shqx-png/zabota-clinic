from datetime import datetime, timedelta, timezone

def test_auth_and_admin_routes(client):
    bad = client.post("/api/auth/token", data={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401
    good = client.post("/api/auth/token", data={"username": "admin", "password": "TestPassword123!"})
    assert good.status_code == 200
    token = good.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/admin/appointments", headers=headers).status_code == 200

def test_public_catalog_and_appointment(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/services").status_code == 200
    body = {
        "patient_name": "Иван Иванов",
        "phone": "+7 999 123-45-67",
        "preferred_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        "comment": "Тестовая заявка",
        "consent": True,
    }
    response = client.post("/api/appointments", json=body)
    assert response.status_code == 201
    assert response.json()["status"] == "new"
