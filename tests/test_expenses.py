"""
Test suite for the Smart Expense Tracker API.

All 12 cases (10 required + 2 additional edge cases) are covered.

Isolation strategy:
  An `autouse` fixture resets the in-memory store and removes the
  expenses.json file before each test.  This guarantees test order
  independence — no test can inherit state from a previous one.
"""

import os
import pytest
from fastapi.testclient import TestClient

from src.main import app
import src.storage as storage

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def clean_store():
    """Reset in-memory store and remove the JSON persistence file before each test."""
    storage.reset_store()
    if os.path.exists("expenses.json"):
        os.remove("expenses.json")
    yield
    # Post-test teardown (belt-and-suspenders)
    storage.reset_store()
    if os.path.exists("expenses.json"):
        os.remove("expenses.json")


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

VALID_PAYLOAD = {
    "title": "Lunch",
    "amount": 12.50,
    "category": "Food",
    "date": "2026-08-01",
}


def _create_expense(**overrides) -> dict:
    """POST /expenses with VALID_PAYLOAD merged with any overrides; return JSON."""
    payload = {**VALID_PAYLOAD, **overrides}
    resp = client.post("/expenses", json=payload)
    return resp


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCreateExpense:
    def test_valid_expense_returns_201_with_id(self):
        """Add a valid expense → 201, response has an id."""
        resp = _create_expense()
        assert resp.status_code == 201
        body = resp.json()
        assert "id" in body
        assert body["title"] == "Lunch"
        assert body["amount"] == 12.50
        assert body["category"] == "Food"
        assert body["date"] == "2026-08-01"

    def test_invalid_amount_zero_returns_422(self):
        """Add an expense with amount = 0 → 422."""
        resp = _create_expense(amount=0)
        assert resp.status_code == 422

    def test_invalid_amount_negative_returns_422(self):
        """Add an expense with amount < 0 → 422."""
        resp = _create_expense(amount=-5.0)
        assert resp.status_code == 422

    def test_missing_title_returns_422(self):
        """Add an expense with missing required field (title) → 422."""
        payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "title"}
        resp = client.post("/expenses", json=payload)
        assert resp.status_code == 422

    def test_missing_amount_returns_422(self):
        """Add an expense with missing required field (amount) → 422."""
        payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "amount"}
        resp = client.post("/expenses", json=payload)
        assert resp.status_code == 422


class TestListExpenses:
    def test_list_all_returns_correct_count_and_content(self):
        """List all expenses → returns correct count/content."""
        _create_expense(title="Lunch", category="Food")
        _create_expense(title="Taxi", category="Travel", amount=20.0)

        resp = client.get("/expenses")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 2
        titles = {e["title"] for e in body}
        assert titles == {"Lunch", "Taxi"}

    def test_filter_by_category_returns_matching_only(self):
        """Filter by category → returns only matching expenses."""
        _create_expense(title="Lunch", category="Food")
        _create_expense(title="Taxi", category="Travel", amount=20.0)

        resp = client.get("/expenses?category=Food")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 1
        assert body[0]["category"] == "Food"

    def test_filter_by_nonexistent_category_returns_empty_list(self):
        """Filter by a category with no matches → returns empty list, not an error."""
        _create_expense(title="Lunch", category="Food")

        resp = client.get("/expenses?category=Nonexistent")
        assert resp.status_code == 200
        assert resp.json() == []


class TestTotal:
    def test_total_overall_is_correct_sum(self):
        """Total overall → correct sum."""
        _create_expense(amount=10.0, category="Food")
        _create_expense(amount=20.0, category="Travel")

        resp = client.get("/expenses/total")
        assert resp.status_code == 200
        assert resp.json()["total"] == pytest.approx(30.0)

    def test_total_by_category_is_scoped_correctly(self):
        """Total by category → correct sum, scoped correctly."""
        _create_expense(amount=10.0, category="Food")
        _create_expense(amount=5.0, category="Food")
        _create_expense(amount=20.0, category="Travel")

        resp = client.get("/expenses/total?category=Food")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == pytest.approx(15.0)
        assert body["category"] == "Food"


class TestDeleteExpense:
    def test_delete_existing_expense_succeeds_and_is_gone(self):
        """Delete an existing expense → success, and it's gone from a subsequent GET."""
        resp = _create_expense()
        expense_id = resp.json()["id"]

        delete_resp = client.delete(f"/expenses/{expense_id}")
        assert delete_resp.status_code == 204

        list_resp = client.get("/expenses")
        ids = [e["id"] for e in list_resp.json()]
        assert expense_id not in ids

    def test_delete_nonexistent_id_returns_404(self):
        """Delete a non-existent id → 404."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = client.delete(f"/expenses/{fake_id}")
        assert resp.status_code == 404
