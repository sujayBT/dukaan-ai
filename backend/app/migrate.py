"""Database migration script for DukaanAI.

Run with:  python migrate.py

This script safely migrates pre-authentication databases to support the
authentication system without deleting or resetting any existing data.

It performs the following idempotent operations:
  1. Creates the `users` table if it does not exist.
  2. Adds the `owner_id` column to `transactions` if it does not exist.

Existing transactions are NOT modified. Transactions without an owner
(owner_id IS NULL) are NOT silently assigned to any user — they simply
won't appear in any authenticated user's queries, since all transaction
queries filter by owner_id == current_user.id.

To assign orphaned transactions to a specific user, update them manually
via SQL or a one-off script after creating a user account.
"""

import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/dukana.db")
engine = create_engine(DATABASE_URL)


def _table_exists(conn, table_name: str) -> bool:
    result = conn.execute(
        text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=:name"
        ),
        {"name": table_name},
    )
    return result.fetchone() is not None


def _column_exists(conn, table_name: str, column_name: str) -> bool:
    result = conn.execute(text(f"PRAGMA table_info({table_name})"))
    columns = [row[1] for row in result.fetchall()]
    return column_name in columns


def run_migration() -> None:
    with engine.begin() as conn:
        # 1. Create users table if missing
        if not _table_exists(conn, "users"):
            print("Creating `users` table...")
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
                text("CREATE INDEX ix_users_username ON users (username)")
            )
            conn.execute(
                text("CREATE INDEX ix_users_id ON users (id)")
            )
            print("  `users` table created.")
        else:
            print("`users` table already exists — skipping.")

        # 2. Add owner_id column to transactions if missing
        if _table_exists(conn, "transactions"):
            if not _column_exists(conn, "transactions", "owner_id"):
                print("Adding `owner_id` column to `transactions`...")
                conn.execute(
                    text(
                        "ALTER TABLE transactions ADD COLUMN owner_id INTEGER"
                    )
                )
                conn.execute(
                    text(
                        "CREATE INDEX ix_transactions_owner_id ON transactions (owner_id)"
                    )
                )
                print(
                    "  `owner_id` column added (nullable). Existing rows have NULL owner_id."
                )
            else:
                print("`owner_id` column already exists — skipping.")
        else:
            print(
                "`transactions` table does not exist yet — it will be created by the app on startup."
            )

    print("Migration complete.")


if __name__ == "__main__":
    run_migration()
