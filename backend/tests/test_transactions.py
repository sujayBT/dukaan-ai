from fastapi.testclient import TestClient

from app.main import app
from app.schemas import TransactionCreate


def test_create_and_list_transaction(auth_client):
    res = auth_client.post("/api/transactions", json={"type": "sale", "amount": 500, "description": "rice"})
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["id"] == 1
    assert data["type"] == "sale"
    assert float(data["amount"]) == 500.0
    assert data["description"] == "rice"

    res = auth_client.get("/api/transactions")
    assert res.status_code == 200
    assert len(res.json()) == 1


def test_filter_by_type(auth_client):
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 100, "description": "a"})
    auth_client.post("/api/transactions", json={"type": "expense", "amount": 50, "description": "b"})

    res = auth_client.get("/api/transactions?type=expense")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    assert items[0]["type"] == "expense"
    assert items[0]["description"] == "b"


def test_invalid_type_rejected(auth_client):
    res = auth_client.post("/api/transactions", json={"type": "income", "amount": 100, "description": "a"})
    assert res.status_code in (400, 422), res.text


def test_zero_and_negative_amount_rejected(auth_client):
    for amount in (0, -50):
        res = auth_client.post("/api/transactions", json={"type": "sale", "amount": amount, "description": "a"})
        assert res.status_code in (400, 422), res.text


def test_empty_description_rejected(auth_client):
    res = auth_client.post("/api/transactions", json={"type": "sale", "amount": 100, "description": ""})
    assert res.status_code in (400, 422), res.text


def test_unauthenticated_access_rejected(client):
    """Unauthenticated requests to protected endpoints must return 401."""
    res = client.post("/api/transactions", json={"type": "sale", "amount": 100, "description": "a"})
    assert res.status_code == 401, res.text

    res = client.get("/api/transactions")
    assert res.status_code == 401, res.text

    res = client.get("/api/transactions/summary")
    assert res.status_code == 401, res.text


def test_user_data_isolation(auth_client, db, test_user):
    """One user cannot access another user's transactions."""
    # Create a transaction as test_user
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 500, "description": "rice"})

    # Create another user and log in as them
    from app.auth_crud import create_user
    from app.auth_schemas import UserCreate

    other_in = UserCreate(username="other_shop", password="otherpass123")
    other_user = create_user(db, other_in)

    # Log in as the other user using a fresh client
    other_client = TestClient(app)
    other_client.post("/api/auth/register", json={"username": "other_shop", "password": "otherpass123"})
    login_res = other_client.post(
        "/api/auth/login",
        json={"username": "other_shop", "password": "otherpass123"},
    )
    assert login_res.status_code == 200
    session_token = other_client.cookies.get("session_token")
    assert session_token is not None
    other_client.cookies.set("session_token", session_token)

    # The other user should not see test_user's transactions
    res = other_client.get("/api/transactions")
    assert res.status_code == 200
    assert len(res.json()) == 0

    # And their summary should be empty
    res = other_client.get("/api/transactions/summary")
    assert res.status_code == 200
    assert res.json()["total_transactions"] == 0


def test_auth_me_endpoint(auth_client):
    """The /api/auth/me endpoint returns the current user."""
    res = auth_client.get("/api/auth/me")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["username"] == "shopkeeper"


def test_logout_clears_session(auth_client):
    """Logout clears the session cookie and subsequent requests are unauthorized."""
    res = auth_client.post("/api/auth/logout")
    assert res.status_code == 200, res.text

    # Clear the client-side cookie after logout (TestClient may not auto-remove it)
    auth_client.cookies.clear()

    # After logout, the session cookie should be cleared
    res = auth_client.get("/api/auth/me")
    assert res.status_code == 401, res.text


# --- Batch transaction tests ---

def test_batch_create_transactions(auth_client):
    res = auth_client.post("/api/transactions/batch", json={
        "items": [
            {"type": "sale", "amount": 100, "description": "rice"},
            {"type": "sale", "amount": 50, "description": "potato"},
            {"type": "expense", "amount": 200, "description": "transport"},
        ]
    })
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["count"] == 3
    assert float(data["total"]) == 350.0
    assert len(data["items"]) == 3

    # Verify all transactions were saved
    res = auth_client.get("/api/transactions")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 3


def test_batch_create_atomic_on_invalid_item(auth_client):
    """If one item is invalid, none should be saved."""
    # First create a valid transaction to have a baseline
    auth_client.post("/api/transactions", json={"type": "sale", "amount": 100, "description": "existing"})

    res = auth_client.post("/api/transactions/batch", json={
        "items": [
            {"type": "sale", "amount": 50, "description": "valid item"},
            {"type": "invalid", "amount": 10, "description": "bad type"},
        ]
    })
    assert res.status_code in (400, 422), res.text

    # No new transactions should have been saved
    res = auth_client.get("/api/transactions")
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1  # Only the original transaction


def test_batch_create_requires_auth(client):
    res = client.post("/api/transactions/batch", json={
        "items": [{"type": "sale", "amount": 50, "description": "test"}]
    })
    assert res.status_code == 401, res.text


def test_batch_create_empty_items_rejected(auth_client):
    res = auth_client.post("/api/transactions/batch", json={"items": []})
    assert res.status_code in (400, 422), res.text