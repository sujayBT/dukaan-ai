from datetime import date


def test_summary_today(auth_client):
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 500, "description": "rice"})
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 250, "description": "wheat"})
    auth_client.post("/api/transactions", json={"type": "expense", "amount": 200, "description": "transport"})

    res = auth_client.get("/api/transactions/summary")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["date"] == date.today().isoformat()
    assert float(data["total_sales"]) == 750.0
    assert float(data["total_expenses"]) == 200.0
    assert float(data["net_balance"]) == 550.0
    assert data["total_transactions"] == 3
    assert data["sales_count"] == 2
    assert data["expense_count"] == 1


def test_summary_defaults_to_zero(auth_client):
    res = auth_client.get("/api/transactions/summary")
    assert res.status_code == 200
    data = res.json()
    assert float(data["total_sales"]) == 0
    assert float(data["net_balance"]) == 0
    assert data["total_transactions"] == 0


def test_summary_for_specific_date(auth_client):
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 100, "description": "a"})
    res = auth_client.get("/api/transactions/summary?date=2026-01-01")
    assert res.status_code == 200
    assert res.json()["date"] == "2026-01-01"
    assert res.json()["total_transactions"] == 0


def test_summary_uses_ist_today(auth_client):
    """Transactions recorded now should appear in today's IST summary."""
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 500, "description": "rice"})
    res = auth_client.get("/api/transactions/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["date"] == date.today().isoformat()
    assert float(data["total_sales"]) == 500.0
    assert data["total_transactions"] == 1


def test_summary_requires_auth(client):
    """Unauthenticated requests to summary must return 401."""
    res = client.get("/api/transactions/summary")
    assert res.status_code == 401, res.text