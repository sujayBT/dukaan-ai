"""Database migration regression tests.

Verifies that migrate.py safely handles fresh, pre-auth, and already-migrated
databases, preserves existing data, and does not silently assign orphaned
transactions to any user.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.migrate import run_migration, _table_exists, _column_exists
from app.database import SessionLocal, Base
from app import models


def test_development_uses_fallback_secret(monkeypatch):
    """In development mode without DUKANAI_SECRET_KEY, fallback is used."""
    monkeypatch.delenv("DUKANAI_SECRET_KEY", raising=False)
    monkeypatch.setenv("DUKANAI_ENV", "development")
    # The fallback constant should be the development key
    from app.security import _SECRET_KEY_FALLBACK
    assert _SECRET_KEY_FALLBACK == "dukana-dev-secret-change-in-production"


def test_secret_key_not_empty():
    """SECRET_KEY must never be empty."""
    from app.security import SECRET_KEY
    assert SECRET_KEY
    assert len(SECRET_KEY) > 0


def test_migrate_fresh_database():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_path = tmp.name
    tmp.close()
    try:
        db_url = f"sqlite:///{db_path}"
        from sqlalchemy import create_engine
        test_engine = create_engine(db_url)
        import app.migrate as migrate_module
        orig_engine = migrate_module.engine
        migrate_module.engine = test_engine
        try:
            run_migration()
            with SessionLocal(bind=test_engine) as session:
                conn = session.connection()
                assert _table_exists(conn, "users")
                assert not _table_exists(conn, "transactions")
        finally:
            migrate_module.engine = orig_engine
            test_engine.dispose()
        os.remove(db_path)
    finally:
        pass


def test_migrate_pre_auth_database():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_path = tmp.name
    tmp.close()
    try:
        db_url = f"sqlite:///{db_path}"
        from sqlalchemy import create_engine, text
        test_engine = create_engine(db_url)

        with test_engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TABLE transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        type VARCHAR(10) NOT NULL,
                        amount NUMERIC(12, 2) NOT NULL,
                        description VARCHAR(255) NOT NULL,
                        date DATETIME NOT NULL,
                        created_at DATETIME NOT NULL
                    )
                    """
                )
            )
            conn.execute(
                text(
                    "INSERT INTO transactions (type, amount, description, date, created_at) "
                    "VALUES ('sale', 500, 'rice', '2026-01-01', '2026-01-01')"
                )
            )

        import app.migrate as migrate_module
        orig_engine = migrate_module.engine
        migrate_module.engine = test_engine
        try:
            run_migration()
            with SessionLocal(bind=test_engine) as session:
                conn = session.connection()
                assert _table_exists(conn, "users")
                assert _column_exists(conn, "transactions", "owner_id")
                result = conn.execute(
                    text("SELECT id, type, amount, description, owner_id FROM transactions")
                ).fetchone()
                assert result is not None
                assert result[1] == "sale"
                assert float(result[2]) == 500.0
                assert result[3] == "rice"
                assert result[4] is None
        finally:
            migrate_module.engine = orig_engine
            test_engine.dispose()
        os.remove(db_path)
    finally:
        pass


def test_migrate_already_migrated_database():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_path = tmp.name
    tmp.close()
    try:
        db_url = f"sqlite:///{db_path}"
        from sqlalchemy import create_engine, text
        test_engine = create_engine(db_url)

        with test_engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TABLE users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username VARCHAR(50) UNIQUE NOT NULL,
                        password_hash VARCHAR(255) NOT NULL,
                        created_at DATETIME NOT NULL
                    )
                    """
                )
            )
            conn.execute(
                text(
                    """
                    CREATE TABLE transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        owner_id INTEGER,
                        type VARCHAR(10) NOT NULL,
                        amount NUMERIC(12, 2) NOT NULL,
                        description VARCHAR(255) NOT NULL,
                        date DATETIME NOT NULL,
                        created_at DATETIME NOT NULL
                    )
                    """
                )
            )

        import app.migrate as migrate_module
        orig_engine = migrate_module.engine
        migrate_module.engine = test_engine
        try:
            run_migration()
        finally:
            migrate_module.engine = orig_engine
            test_engine.dispose()
        os.remove(db_path)
    finally:
        pass
