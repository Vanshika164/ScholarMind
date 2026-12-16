"""Tests for authentication routes, JWT security, and database models."""

def test_register_login_and_profile(client):
    reg_payload = {
        "email": "researcher@example.com",
        "full_name": "Ada Lovelace",
        "password": "StrongPassword123!",
    }
    resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "researcher@example.com"

    # Duplicate email returns 409
    dup_resp = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_resp.status_code == 409

    # Login succeeds
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "researcher@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # Profile check
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Ada Lovelace"

    # Invalid password rejected
    bad_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "researcher@example.com", "password": "WrongPassword"},
    )
    assert bad_resp.status_code == 401
