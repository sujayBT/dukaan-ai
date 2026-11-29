from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TransactionBase(BaseModel):
    type: str = Field(pattern=r"^(sale|expense)$", description="Transaction type: sale or expense")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, description="Amount in rupees, must be positive")
    description: str = Field(min_length=1, max_length=255, description="Human readable description")


class TransactionCreate(TransactionBase):
    pass


class TransactionOut(TransactionBase):
    id: int
    date: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ParsedItem(BaseModel):
    """A single parsed item from multi-item voice input."""
    description: str = Field(min_length=1, max_length=255, description="Item description")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, description="Amount in rupees")
    type: Optional[str] = Field(default=None, description="Item type: sale | expense | null (unresolved)")


class ParseResult(BaseModel):
    """Output of the simple local text parser (no AI model involved)."""

    type: Optional[str] = Field(default=None, description="Detected type: sale | expense | null")
    amount: Optional[Decimal] = Field(default=None, description="Detected amount in rupees")
    description: Optional[str] = Field(default=None, description="Detected description")
    confidence: str = Field(pattern=r"^(low|medium|high)$", description="Parser confidence")
    raw: str = Field(description="Original text that was parsed")
    items: Optional[List[ParsedItem]] = Field(default=None, description="Parsed items for multi-item input")
    total: Optional[Decimal] = Field(default=None, description="Total amount across all items")
    is_multi: bool = Field(default=False, description="Whether this is a multi-item transaction")


class BatchTransactionItem(BaseModel):
    """A single item to create in a batch."""
    type: str = Field(pattern=r"^(sale|expense)$", description="Transaction type: sale or expense")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, description="Amount in rupees, must be positive")
    description: str = Field(min_length=1, max_length=255, description="Human readable description")


class BatchTransactionCreate(BaseModel):
    items: List[BatchTransactionItem] = Field(min_length=1, description="List of transactions to create")


class BatchTransactionResponse(BaseModel):
    items: List[TransactionOut]
    total: Decimal
    count: int


class TransactionSummary(BaseModel):
    date: str
    total_sales: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    total_transactions: int
    sales_count: int
    expense_count: int