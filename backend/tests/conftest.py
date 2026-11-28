import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{TEST_DB_PATH}"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
    Base.metadata.drop_all(bind=engine)
    try:
        os.remove(TEST_DB_PATH)
    except OSError:
        pass


@pytest.fixture()
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def test_user(db):
    """Create a test user and return their credentials."""
    from app.auth_crud import create_user
    from app.auth_schemas import UserCreate

    user_in = UserCreate(username="shopkeeper", password="testpass123")
    user = create_user(db, user_in)
    return user


@pytest.fixture()
def auth_client(client, test_user):
    """Return a TestClient authenticated as test_user via session cookie."""
    # Register via API to ensure the full flow works, then login
    client.post("/api/auth/register", json={"username": "shopkeeper", "password": "testpass123"})
    login_res = client.post(
        "/api/auth/login",
        json={"username": "shopkeeper", "password": "testpass123"},
    )
    assert login_res.status_code == 200, login_res.text
    # Extract the session cookie from the response
    session_token = client.cookies.get("session_token")
    assert session_token is not None, "Session cookie not set after login"
    client.cookies.set("session_token", session_token)
    return client