from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app import crud, models, parser
from app.api.auth import get_current_user
from app.database import get_db
from app.schemas import ParseResult, TransactionCreate, TransactionOut, TransactionSummary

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