"""Authentication tests.

Covers registration, login, incorrect password, duplicate registration,
session creation/expiration, logout, invalidated sessions, and unauthorized access.
"""

from fastapi.testclient import TestClient

from app.main import app


def test_register_new_user(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "alice", "password": "password123"},
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["username"] == "alice"
    assert "id" in data
    assert "password_hash" not in data  # password must not be exposed


def test_register_duplicate_username(client):
    client.post(
        "/api/auth/register",
        json={"username": "bob", "password": "password123"},
    )
    res = client.post(
        "/api/auth/register",
        json={"username": "bob", "password": "password123"},
    )
    assert res.status_code == 400, res.text
    assert "already registered" in res.json()["detail"]


def test_login_success(client):
    client.post(
        "/api/auth/register",
        json={"username": "carol", "password": "password123"},
    )
    res = client.post(
        "/api/auth/login",
        json={"username": "carol", "password": "password123"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["access_token"] is not None
    assert data["token_type"] == "bearer"
    # Session cookie must be set
    session_token = client.cookies.get("session_token")
    assert session_token is not None


def test_login_incorrect_password(client):
    client.post(
        "/api/auth/register",
        json={"username": "dave", "password": "password123"},
    )
    res = client.post(
        "/api/auth/login",
        json={"username": "dave", "password": "wrongpassword"},
    )
    assert res.status_code == 401, res.text
    assert "Incorrect" in res.json()["detail"]


def test_login_nonexistent_user(client):
    res = client.post(
        "/api/auth/login",
        json={"username": "ghost", "password": "password123"},
    )
    assert res.status_code == 401, res.text


def test_me_requires_auth(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401, res.text


def test_me_after_login(client):
    client.post(
        "/api/auth/register",
        json={"username": "eve", "password": "password123"},
    )
    client.post(
        "/api/auth/login",
        json={"username": "eve", "password": "password123"},
    )
    res = client.get("/api/auth/me")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["username"] == "eve"


def test_logout(client):
    client.post(
        "/api/auth/register",
        json={"username": "frank", "password": "password123"},
    )
    client.post(
        "/api/auth/login",
        json={"username": "frank", "password": "password123"},
    )
    res = client.post("/api/auth/logout")
    assert res.status_code == 200, res.text

    # After logout, /me should be unauthorized
    res = client.get("/api/auth/me")
    assert res.status_code == 401, res.text


def test_register_validation_short_username(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "ab", "password": "password123"},
    )
    assert res.status_code in (400, 422), res.text


def test_register_validation_short_password(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "validuser", "password": "short"},
    )
    assert res.status_code in (400, 422), res.text


def test_password_not_in_response(client):
    """Password hash must never be returned in API responses."""
    res = client.post(
        "/api/auth/register",
        json={"username": "grace", "password": "password123"},
    )
    assert res.status_code == 201
    data = res.json()
    assert "password_hash" not in data
    assert "password" not in data

    res = client.get("/api/auth/me")
    # Not authenticated yet, so 401
    assert res.status_code == 401

    client.post(
        "/api/auth/login",
        json={"username": "grace", "password": "password123"},
    )
    res = client.get("/api/auth/me")
    assert res.status_code == 200
    data = res.json()
    assert "password_hash" not in data


def test_session_cookie_is_httponly(client):
    client.post(
        "/api/auth/register",
        json={"username": "heidi", "password": "password123"},
    )
    res = client.post(
        "/api/auth/login",
        json={"username": "heidi", "password": "password123"},
    )
    assert res.status_code == 200
    set_cookie = res.headers.get("set-cookie", "")
    assert "HttpOnly" in set_cookie, f"Cookie missing HttpOnly: {set_cookie}"


def test_session_cookie_has_samesite(client):
    client.post(
        "/api/auth/register",
        json={"username": "ivan", "password": "password123"},
    )
    res = client.post(
        "/api/auth/login",
        json={"username": "ivan", "password": "password123"},
    )
    assert res.status_code == 200
    set_cookie = res.headers.get("set-cookie", "")
    assert "SameSite" in set_cookie, f"Cookie missing SameSite: {set_cookie}"


def test_expired_token_rejected(client):
    import time
    from jose import jwt
    from app.security import SECRET_KEY, ALGORITHM

    expired_token = jwt.encode(
        {"sub": "olduser", "exp": time.time() - 3600},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    client.cookies.set("session_token", expired_token)
    res = client.get("/api/auth/me")
    assert res.status_code == 401, res.text


def test_tampered_token_rejected(client):
    client.cookies.set("session_token", "totally.not.a.valid.jwt")
    res = client.get("/api/auth/me")
    assert res.status_code == 401, res.text


def test_login_refresh_logout_flow(client):
    """Full browser-like session flow: register, login, refresh (me), logout."""
    # Register
    res = client.post(
        "/api/auth/register",
        json={"username": "sessionuser", "password": "password123"},
    )
    assert res.status_code == 201, res.text

    # Login — cookie set
    res = client.post(
        "/api/auth/login",
        json={"username": "sessionuser", "password": "password123"},
    )
    assert res.status_code == 200, res.text
    session_token = client.cookies.get("session_token")
    assert session_token is not None

    # Refresh — /me returns user
    res = client.get("/api/auth/me")
    assert res.status_code == 200, res.text
    assert res.json()["username"] == "sessionuser"

    # Logout — cookie cleared
    res = client.post("/api/auth/logout")
    assert res.status_code == 200, res.text
    res = client.get("/api/auth/me")
    assert res.status_code == 401, res.text


def test_cors_preflight_allows_credentials(client):
    """CORS preflight must allow credentials (required for HttpOnly cookies)."""
    res = client.options(
        "/api/auth/me",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert res.status_code == 200, res.text
    assert res.headers.get("access-control-allow-credentials") == "true"