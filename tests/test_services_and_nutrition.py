"""Tests for nutrition lookup, calculation services, and dashboard analytics."""

from backend.services.nutrition_service import calculate_nutrition, search_foods


def test_nutrition_lookup_indian_foods_and_fallback():
    idli = calculate_nutrition("idlis", quantity=2)
    assert idli["matched_food_key"] == "idli"
    assert idli["nutrition_source"] == "curated_db"
    assert idli["calories_est"] == 116.0
    assert "Approximate" in idli["uncertainty_note"]

    dosa = calculate_nutrition("Masala Dosa", quantity=1)
    assert dosa["matched_food_key"] == "masala_dosa"

    unknown = calculate_nutrition("Exotic Dragonfruit Smoothie", quantity=1)
    assert unknown["matched_food_key"] is None
    assert unknown["nutrition_source"] == "approximate_fallback"
    assert "not yet in curated database" in unknown["uncertainty_note"]

    results = search_foods("sambar")
    assert any(r["key"] == "sambar" for r in results)


def test_logging_recalculation_and_dashboard_totals(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "calc@example.com", "password": "Password123", "name": "Calc User"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Log food and edit quantity -> nutrition recalculates
    food = client.post(
        "/api/foods",
        headers=headers,
        json={"meal_type": "lunch", "food_name": "roti", "quantity": 2},
    ).json()
    assert food["calories_est"] == 170.0

    updated = client.put(f"/api/foods/{food['id']}", headers=headers, json={"quantity": 3}).json()
    assert updated["calories_est"] == 255.0

    # Log activity, hydration, sleep
    client.post("/api/activities", headers=headers, json={"activity_type": "walking", "activity_name": "Evening Walk", "duration_minutes": 30})
    client.post("/api/hydration", headers=headers, json={"amount_ml": 750, "beverage_type": "water"})
    client.post("/api/sleep", headers=headers, json={"duration_hours": 8.0, "quality": "excellent"})

    dash = client.get("/api/dashboard", headers=headers).json()
    summary = dash["summary"]
    assert summary["today_meals_count"] == 1
    assert summary["today_activity_minutes"] == 30
    assert summary["today_hydration_ml"] == 750
    assert summary["latest_sleep_hours"] == 8.0
    assert len(dash["charts"]["labels"]) == 7
    assert dash["charts"]["activity_minutes"][-1] == 30
    assert dash["charts"]["hydration_ml"][-1] == 750
