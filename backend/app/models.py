from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String

from app.database import Base


class User(Base):
    """A registered shop owner."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class Transaction(Base):
    """A single sale or expense recorded by a shopkeeper."""

    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    # NOTE: owner_id is nullable=True to allow safe migration of pre-authentication
    # databases. Existing transactions without an owner are NOT silently assigned
    # to any user — they simply won't appear in any user's queries (all queries
    # filter by owner_id == current_user.id). A migration script (migrate.py) can
    # be run to explicitly assign orphaned transactions to a specific user.
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    type = Column(String(10), nullable=False)  # "sale" | "expense"
    amount = Column(Numeric(12, 2), nullable=False)
    description = Column(String(255), nullable=False)
    date = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        CheckConstraint(type.in_(["sale", "expense"]), name="chk_transaction_type"),
    )