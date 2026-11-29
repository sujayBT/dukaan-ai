from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.database import IST, now_ist
from app.schemas import BatchTransactionCreate, TransactionCreate


def create_transaction(db: Session, tx: TransactionCreate, owner_id: int) -> models.Transaction:
    now = now_ist()
    db_tx = models.Transaction(
        owner_id=owner_id,
        type=tx.type,
        amount=tx.amount,
        description=tx.description,
        date=now,
        created_at=now,
    )
    db.add(db_tx)
    db.commit()
    db.refresh(db_tx)
    return db_tx


def get_transactions(db: Session, owner_id: int, tx_type: Optional[str] = None):
    query = db.query(models.Transaction).filter(models.Transaction.owner_id == owner_id)
    if tx_type:
        query = query.filter(models.Transaction.type == tx_type)
    return query.order_by(models.Transaction.date.desc(), models.Transaction.id.desc()).all()


def _day_bounds_ist(day: date):
    """Return (start, end) datetimes in IST covering the whole Indian calendar day."""
    start = datetime.combine(day, datetime.min.time()).replace(tzinfo=IST)
    end = datetime.combine(day, datetime.max.time()).replace(tzinfo=IST)
    return start, end


def get_summary(db: Session, owner_id: int, day: date):
    start, end = _day_bounds_ist(day)
    query = db.query(models.Transaction).filter(
        models.Transaction.owner_id == owner_id,
        models.Transaction.date >= start,
        models.Transaction.date <= end,
    )

    sales = (
        query.filter(models.Transaction.type == "sale")
        .with_entities(func.coalesce(func.sum(models.Transaction.amount), 0))
        .scalar()
    ) or 0
    expenses = (
        query.filter(models.Transaction.type == "expense")
        .with_entities(func.coalesce(func.sum(models.Transaction.amount), 0))
        .scalar()
    ) or 0

    return {
        "date": day.isoformat(),
        "total_sales": sales,
        "total_expenses": expenses,
        "net_balance": sales - expenses,
        "total_transactions": query.count(),
        "sales_count": query.filter(models.Transaction.type == "sale").count(),
        "expense_count": query.filter(models.Transaction.type == "expense").count(),
    }


def create_transactions_batch(
    db: Session, items: List[BatchTransactionCreate], owner_id: int
) -> List[models.Transaction]:
    """Create multiple transactions atomically.

    All items are created in a single database transaction. If any item fails
    validation, none are saved.
    """
    now = now_ist()
    created: List[models.Transaction] = []
    for item in items:
        db_tx = models.Transaction(
            owner_id=owner_id,
            type=item.type,
            amount=item.amount,
            description=item.description,
            date=now,
            created_at=now,
        )
        db.add(db_tx)
        created.append(db_tx)
    db.commit()
    for tx in created:
        db.refresh(tx)
    return created