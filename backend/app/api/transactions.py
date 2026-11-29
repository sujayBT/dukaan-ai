from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app import crud, models, parser
from app.api.auth import get_current_user
from app.database import get_db
from app.schemas import (
    BatchTransactionCreate,
    BatchTransactionResponse,
    ParseResult,
    TransactionCreate,
    TransactionOut,
    TransactionSummary,
)

router = APIRouter(prefix="/transactions")


@router.post("", response_model=TransactionOut, status_code=201, tags=["transactions"])
def create_transaction(
    tx: TransactionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Record a new sale or expense for the authenticated shop owner."""
    return crud.create_transaction(db, tx, current_user.id)


@router.post("/batch", response_model=BatchTransactionResponse, status_code=201, tags=["transactions"])
def create_transactions_batch_api(
    payload: BatchTransactionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Record multiple transactions atomically.

    All items are saved in a single database transaction. If any item fails
    validation, none are saved. Every item is associated with the authenticated
    shop owner.
    """
    created = crud.create_transactions_batch(db, payload.items, current_user.id)
    total = sum(float(tx.amount) for tx in created)
    return BatchTransactionResponse(
        items=created,
        total=total,
        count=len(created),
    )


@router.get("", response_model=list[TransactionOut], tags=["transactions"])
def list_transactions(
    request: Request,
    tx_type: Optional[str] = Query(
        None, alias="type", description='Filter by "sale" or "expense"'
    ),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """List transactions for the authenticated shop owner, newest first."""
    return crud.get_transactions(db, current_user.id, tx_type)


@router.get("/summary", response_model=TransactionSummary, tags=["transactions"])
def get_summary(
    request: Request,
    day: Optional[str] = Query(
        None, alias="date", description='Date in YYYY-MM-DD format, defaults to today'
    ),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Dashboard summary for the authenticated shop owner for a given day."""
    target_day = date.fromisoformat(day) if day else date.today()
    return crud.get_summary(db, current_user.id, target_day)


@router.get("/parse", response_model=ParseResult, tags=["transactions"])
def parse_text(text: str):
    """Run the simple local parser over free text. Used to preview a transaction before saving."""
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="text query parameter is required")
    parsed = parser.parse_transaction(text)
    return ParseResult(
        type=parsed.type,
        amount=parsed.amount,
        description=parsed.description,
        confidence=parsed.confidence,
        raw=parsed.raw,
    )


@router.get("/parse/multi", response_model=ParseResult, tags=["transactions"])
def parse_text_multi(text: str):
    """Run the simple local multi-item parser over free text.

    Detects multiple item-and-amount pairs in one sentence (e.g. "I sold rice
    for 100, potato for 50, rava for 200"). Returns a structured result with
    all items and their total.
    """
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="text query parameter is required")
    parsed = parser.parse_transaction_multi(text)
    return ParseResult(
        type=parsed.type,
        amount=parsed.total,
        description=parsed.description,
        confidence=parsed.confidence,
        raw=parsed.raw,
        items=(
            [
                {"description": it.description, "amount": it.amount}
                for it in (parsed.items or [])
            ]
            if parsed.items
            else None
        ),
        total=parsed.total,
        is_multi=parsed.is_multi,
    )