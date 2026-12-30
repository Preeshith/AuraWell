"""Tests for authentication, password reset, profile, and strict user data isolation."""


def _register_user(client, email: str, name: str, password: str = "StrongPass123"):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "name": name,
            "age_range": "25-34",
            "dietary_preferences": ["Vegetarian"],
            "food_allergies": ["Peanuts"],
            "favourite_activities": ["Badminton"],
            "wellness_goals": ["Balanced energy"],
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_register_login_and_protected_routes(client):
    # Unauthenticated access must fail
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/profile").status_code == 401

    reg = _register_user(client, "alice@example.com", "Alice")
    assert reg["user"]["email"] == "alice@example.com"
    assert reg["access_token"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "Password123", "name": "Alice2"},
    )
    assert dup.status_code == 409

    # Login works and invalid password fails
    bad_login = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrong"})
    assert bad_login.status_code == 401

    login = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "StrongPass123"})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    prof = client.get("/api/profile", headers=headers)
    assert prof.status_code == 200
    assert prof.json()["name"] == "Alice"
    assert prof.json()["dietary_preferences"] == ["Vegetarian"]


def test_password_reset_flow(client):
    _register_user(client, "reset@example.com", "Reset User", "OldPass123")
    forgot = client.post("/api/auth/forgot-password", json={"email": "reset@example.com"})
    assert forgot.status_code == 200
    token = forgot.json().get("dev_reset_token")
    assert token

    reset = client.post("/api/auth/reset-password", json={"token": token, "new_password": "NewPass456"})
    assert reset.status_code == 200

    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": "OldPass123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "reset@example.com", "password": "NewPass456"}).status_code == 200


def test_user_data_isolation(client):
    user_a = _register_user(client, "usera@example.com", "User A")
    user_b = _register_user(client, "userb@example.com", "User B")
    headers_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    # User A creates food, activity, hydration, sleep, and chat message
    food = client.post("/api/foods", headers=headers_a, json={"meal_type": "breakfast", "food_name": "idli", "quantity": 2}).json()
    act = client.post("/api/activities", headers=headers_a, json={"activity_type": "sports", "activity_name": "Badminton", "duration_minutes": 45}).json()
    hyd = client.post("/api/hydration", headers=headers_a, json={"amount_ml": 500, "beverage_type": "water"}).json()
    slp = client.post("/api/sleep", headers=headers_a, json={"duration_hours": 7.5, "quality": "good"}).json()
    convos_a = client.get("/api/chat/conversations", headers=headers_a).json()

    # User B sees empty lists and cannot modify/delete User A's records
    assert client.get("/api/foods", headers=headers_b).json() == []
    assert client.get("/api/activities", headers=headers_b).json() == []
    assert client.get("/api/hydration", headers=headers_b).json() == []
    assert client.get("/api/sleep", headers=headers_b).json() == []

    assert client.delete(f"/api/foods/{food['id']}", headers=headers_b).status_code == 404
    assert client.put(f"/api/foods/{food['id']}", headers=headers_b, json={"quantity": 5}).status_code == 404
    assert client.delete(f"/api/activities/{act['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/hydration/{hyd['id']}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/sleep/{slp['id']}", headers=headers_b).status_code == 404
    assert client.get(f"/api/chat/conversations/{convos_a[0]['id']}/messages", headers=headers_b).status_code == 404
