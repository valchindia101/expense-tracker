# tests/test_expense_tracker.py
import pytest
from httpx import AsyncClient
from tests.conftest import register_and_login

pytestmark = pytest.mark.asyncio


async def test_auth_flow_and_protected_routes(client: AsyncClient) -> None:
    unauth_res = await client.get("/expenses")
    assert unauth_res.status_code == 401

    headers = await register_and_login(client, "alice@example.com")

    # Duplicate email registration should conflict
    dup_res = await client.post(
        "/auth/register",
        json={"email": "alice@example.com", "password": "AnotherPassword123!"},
    )
    assert dup_res.status_code == 409

    # Wrong password should fail
    bad_login = await client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid token can access protected endpoint
    ok_res = await client.get("/expenses", headers=headers)
    assert ok_res.status_code == 200
    assert ok_res.json() == []


async def test_user_data_isolation_on_expenses(client: AsyncClient) -> None:
    alice_headers = await register_and_login(client, "alice@example.com")
    bob_headers = await register_and_login(client, "bob@example.com")

    create_res = await client.post(
        "/expenses",
        headers=alice_headers,
        json={
            "category": "Groceries",
            "amount": "2450.00",
            "spent_at": "2026-12-03",
            "note": "Weekly produce",
        },
    )
    assert create_res.status_code == 201
    alice_expense = create_res.json()
    assert alice_expense["category"] == "groceries"
    expense_id = alice_expense["id"]

    # Bob should not see Alice's expense in his list
    bob_list = await client.get("/expenses", headers=bob_headers)
    assert bob_list.status_code == 200
    assert bob_list.json() == []

    # Bob cannot update or delete Alice's expense (returns 404 to avoid leaking existence)
    bob_patch = await client.patch(
        f"/expenses/{expense_id}",
        headers=bob_headers,
        json={"amount": "1.00"},
    )
    assert bob_patch.status_code == 404

    bob_delete = await client.delete(f"/expenses/{expense_id}", headers=bob_headers)
    assert bob_delete.status_code == 404


async def test_expense_validation_and_filtering(client: AsyncClient) -> None:
    headers = await register_and_login(client, "alice@example.com")

    # Reject non-positive amount
    bad_amount = await client.post(
        "/expenses",
        headers=headers,
        json={"category": "food", "amount": "0.00", "spent_at": "2026-12-04"},
    )
    assert bad_amount.status_code == 422

    # Seed multiple expenses across dates and categories
    payloads = [
        {"category": "Transport", "amount": "600.00", "spent_at": "2026-12-01", "note": "Commute"},
        {"category": "Transport", "amount": "1200.00", "spent_at": "2026-12-04", "note": "Trip"},
        {"category": "Food", "amount": "3500.00", "spent_at": "2026-12-05", "note": "Dinner"},
        {"category": "Food", "amount": "900.00", "spent_at": "2026-11-20", "note": "November lunch"},
    ]
    for item in payloads:
        res = await client.post("/expenses", headers=headers, json=item)
        assert res.status_code == 201

    # Filter by category, date range, and amount
    filtered = await client.get(
        "/expenses",
        headers=headers,
        params={
            "category": "transport",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "min_amount": "1000.00",
        },
    )
    assert filtered.status_code == 200
    items = filtered.json()
    assert len(items) == 1
    assert items[0]["amount"] == "1200.00"
    assert items[0]["note"] == "Trip"


async def test_monthly_summary_and_over_budget_detection(client: AsyncClient) -> None:
    headers = await register_and_login(client, "alice@example.com")

    # Invalid month format should return 422
    bad_month = await client.get("/summaries/monthly", headers=headers, params={"month": "2026-13"})
    assert bad_month.status_code == 422

    # Set budgets for December 2026: food = 3000.00, transport = 2000.00, utilities = 1500.00 (0 spent)
    for category, limit in [("food", "3000.00"), ("transport", "2000.00"), ("utilities", "1500.00")]:
        res = await client.put(
            "/budgets",
            headers=headers,
            json={"category": category, "month": "2026-12", "monthly_limit": limit},
        )
        assert res.status_code == 200

    # Log expenses:
    # - food: 3600.00 (over budget by 600.00)
    # - transport: 1000.00 (under budget by 1000.00)
    # - entertainment: 800.00 (unbudgeted spend)
    expenses = [
        {"category": "food", "amount": "3600.00", "spent_at": "2026-12-02"},
        {"category": "transport", "amount": "1000.00", "spent_at": "2026-12-03"},
        {"category": "entertainment", "amount": "800.00", "spent_at": "2026-12-04"},
    ]
    for exp in expenses:
        r = await client.post("/expenses", headers=headers, json=exp)
        assert r.status_code == 201

    summary_res = await client.get("/summaries/monthly", headers=headers, params={"month": "2026-12"})
    assert summary_res.status_code == 200
    summary = summary_res.json()

    assert summary["month"] == "2026-12"
    assert summary["total_budget"] == "6500.00"
    assert summary["total_spent"] == "5400.00"
    assert summary["total_remaining"] == "1100.00"

    by_cat = {row["category"]: row for row in summary["categories"]}

    assert by_cat["food"]["over_budget"] is True
    assert by_cat["food"]["remaining_amount"] == "-600.00"
    assert by_cat["food"]["utilization_pct"] == "120.00"

    assert by_cat["transport"]["over_budget"] is False
    assert by_cat["transport"]["remaining_amount"] == "1000.00"
    assert by_cat["transport"]["utilization_pct"] == "50.00"

    assert by_cat["utilities"]["spent_amount"] == "0.00"
    assert by_cat["utilities"]["remaining_amount"] == "1500.00"
    assert by_cat["utilities"]["over_budget"] is False

    assert by_cat["entertainment"]["budget_limit"] is None
    assert by_cat["entertainment"]["remaining_amount"] is None
    assert by_cat["entertainment"]["over_budget"] is False