"""
Tests for restocking API endpoints (recommendations, restock orders, submitted orders).
"""
import pytest


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test recommendations response has items and totals with the expected fields."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        assert response.status_code == 200

        data = response.json()
        assert "items" in data
        assert "totals" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0

        first = data["items"][0]
        for field in ["sku", "name", "category", "warehouse", "current_stock",
                      "forecast_demand", "gap", "recommended_qty", "unit_cost", "line_total"]:
            assert field in first

        totals = data["totals"]
        assert totals["budget"] == 50000
        assert "total_cost" in totals
        assert "remaining" in totals

    def test_recommendations_respect_budget(self, client):
        """Test that total cost never exceeds the budget and remaining is consistent."""
        for budget in [1000, 25000, 100000, 250000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            totals = data["totals"]
            assert totals["total_cost"] <= budget + 0.01
            assert abs(totals["remaining"] - (budget - totals["total_cost"])) < 0.01

            calculated = sum(item["line_total"] for item in data["items"])
            assert abs(calculated - totals["total_cost"]) < 0.01

    def test_recommendations_sorted_by_gap_descending(self, client):
        """Test that items are ranked by demand gap, largest first."""
        data = client.get("/api/restocking/recommendations?budget=250000").json()
        gaps = [item["gap"] for item in data["items"]]
        assert gaps == sorted(gaps, reverse=True)

    def test_recommendation_quantities_and_gaps(self, client):
        """Test gap = forecast - stock, qty is between 1 and gap, and line totals are correct."""
        data = client.get("/api/restocking/recommendations?budget=250000").json()
        for item in data["items"]:
            assert item["gap"] == item["forecast_demand"] - item["current_stock"]
            assert item["gap"] > 0
            assert 1 <= item["recommended_qty"] <= item["gap"]
            assert abs(item["line_total"] - item["recommended_qty"] * item["unit_cost"]) < 0.01

    def test_recommendations_zero_budget(self, client):
        """Test that a zero budget yields no recommendations."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["totals"]["total_cost"] == 0
        assert data["totals"]["remaining"] == 0

    def test_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 422

    def test_recommendations_use_forecast_when_available(self, client):
        """Test that SKUs present in demand forecasts use the forecasted demand."""
        forecasts = client.get("/api/demand").json()
        inventory = client.get("/api/inventory").json()
        forecast_by_sku = {f["item_sku"]: f["forecasted_demand"] for f in forecasts}
        data = client.get("/api/restocking/recommendations?budget=250000").json()

        for item in data["items"]:
            if item["sku"] in forecast_by_sku:
                assert item["forecast_demand"] == forecast_by_sku[item["sku"]]
            else:
                inv = next(i for i in inventory if i["sku"] == item["sku"])
                assert item["forecast_demand"] == inv["reorder_point"] * 2


class TestRestockOrders:
    """Test suite for POST /api/orders/restock and GET /api/orders/submitted."""

    def test_create_restock_order(self, client):
        """Test creating a restock order returns a submitted order with lead times."""
        recs = client.get("/api/restocking/recommendations?budget=20000").json()
        payload = {
            "budget": 20000,
            "items": [{"sku": r["sku"], "quantity": r["recommended_qty"]} for r in recs["items"]],
        }
        response = client.post("/api/orders/restock", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["id"].startswith("RST-")
        assert order["status"] == "submitted"
        assert order["budget"] == 20000
        assert "created_at" in order and "T" in order["created_at"]
        assert len(order["items"]) == len(payload["items"])
        assert abs(order["total_cost"] - recs["totals"]["total_cost"]) < 0.01

        for item in order["items"]:
            assert isinstance(item["lead_time_days"], int)
            assert 5 <= item["lead_time_days"] <= 21
            assert "T" in item["expected_delivery"]
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_created_order_appears_in_submitted_list(self, client):
        """Test that a created order is returned by GET /api/orders/submitted."""
        created = client.post(
            "/api/orders/restock",
            json={"budget": 5000, "items": [{"sku": "PCB-001", "quantity": 10}]},
        ).json()

        response = client.get("/api/orders/submitted")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        ids = [o["id"] for o in data]
        assert created["id"] in ids
        # Newest first
        assert data[0]["id"] == created["id"]

    def test_create_restock_order_unknown_sku(self, client):
        """Test that an unknown SKU returns 404."""
        response = client.post(
            "/api/orders/restock",
            json={"budget": 100, "items": [{"sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_restock_order_empty_items(self, client):
        """Test that an empty items list is rejected."""
        response = client.post("/api/orders/restock", json={"budget": 100, "items": []})
        assert response.status_code == 422

    def test_create_restock_order_invalid_quantity(self, client):
        """Test that a non-positive quantity is rejected by validation."""
        response = client.post(
            "/api/orders/restock",
            json={"budget": 100, "items": [{"sku": "PCB-001", "quantity": 0}]},
        )
        assert response.status_code == 422

    def test_existing_orders_endpoint_unaffected(self, client):
        """Test that /api/orders and /api/orders/{id} still behave as before."""
        response = client.get("/api/orders")
        assert response.status_code == 200
        orders = response.json()
        assert len(orders) > 0
        first_id = orders[0]["id"]
        assert client.get(f"/api/orders/{first_id}").status_code == 200
        assert client.get("/api/orders/nonexistent-999").status_code == 404
