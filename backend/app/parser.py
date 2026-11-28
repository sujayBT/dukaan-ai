"""Simple local rule-based transaction parser.

This is NOT an AI model. It uses keyword matching and regular expressions to
extract the transaction type, amount and description from free-text input.
"""

import re
from dataclasses import dataclass
from typing import Optional

SALE_KEYWORDS = {
    "sell",
    "sold",
    "sale",
    "sales",
    "income",
    "receive",
    "received",
    "earn",
    "earned",
    "collected",
}
EXPENSE_KEYWORDS = {
    "spend",
    "spent",
    "expense",
    "expenses",
    "pay",
    "paid",
    "cost",
    "costs",
    "buy",
    "bought",
    "purchase",
    "purchased",
}

# Common misspellings / shorthand for currency words, e.g. "rupes" -> rupees.
CURRENCY_WORDS = {
    "₹",
    "rs",
    "r",
    "inr",
    "rupee",
    "rupees",
    "rupes",
    "rupaye",
    "taka",
}

# Matches amounts with or without a currency symbol/word, e.g. "500", "₹1,250",
# "200 rupees", "rs 99", "200 rupes".
# Longer currency words are listed first so they win over shorter prefixes (e.g.
# "rupes" before "r").
AMOUNT_RE = re.compile(
    r"(?:rupaye?|rupees?|rupes?|rs\.?|r\.?|inr|₹)\s*(\d[\d,]*(?:\.\d+)?)"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(?:rupaye?|rupees?|rupes?|rs\.?|r\.?|inr|₹)",
    re.IGNORECASE,
)
PLAIN_NUMBER_RE = re.compile(r"\b(\d[\d,]*(?:\.\d+)?)\b")


def _to_amount(text: str) -> float:
    return float(text.replace(",", ""))


def _default_description(tx_type: Optional[str]) -> str:
    if tx_type == "sale":
        return "Sale"
    if tx_type == "expense":
        return "Expense"
    return "Transaction"


@dataclass
class ParsedTransaction:
    type: Optional[str]
    amount: Optional[float]
    description: Optional[str]
    confidence: str
    raw: str


def parse_transaction(text: str) -> ParsedTransaction:
    """Parse free text into (type, amount, description) using heuristics."""
    raw = text.strip()
    lowered = raw.lower()
    words = lowered.split()

    sale_hits = [w for w in SALE_KEYWORDS if w in words]
    expense_hits = [w for w in EXPENSE_KEYWORDS if w in words]

    tx_type: Optional[str] = None
    if sale_hits and expense_hits:
        sale_pos = min(lowered.find(w) for w in sale_hits)
        expense_pos = min(lowered.find(w) for w in expense_hits)
        tx_type = "sale" if sale_pos <= expense_pos else "expense"
    elif sale_hits:
        tx_type = "sale"
    elif expense_hits:
        tx_type = "expense"

    amount: Optional[float] = None
    amount_match = AMOUNT_RE.search(lowered)
    if amount_match:
        amount = _to_amount(amount_match.group(1) or amount_match.group(2))
    else:
        plain = PLAIN_NUMBER_RE.search(lowered)
        if plain:
            amount = _to_amount(plain.group(1))

    description = raw
    # Remove the matched amount span from the description. When AMOUNT_RE
    # matched (currency word present) use its span; otherwise fall back to the
    # plain-number match span.
    if amount_match:
        description = description[: amount_match.start()] + description[amount_match.end() :]
    elif plain:
        description = description[: plain.start()] + description[plain.end() :]
    description = re.sub(r"^(i|i\s+)\s*", "", description, flags=re.IGNORECASE)
    # Remove currency words too so they don't leak into the description.
    for cw in CURRENCY_WORDS:
        description = re.sub(rf"\b{re.escape(cw)}\b", " ", description, flags=re.IGNORECASE)
    for kw in SALE_KEYWORDS | EXPENSE_KEYWORDS:
        description = re.sub(rf"\b{re.escape(kw)}\b", " ", description, flags=re.IGNORECASE)
    description = re.sub(r"\b(for|on|at|in|a|an|the|some)\b", " ", description, flags=re.IGNORECASE)
    description = re.sub(r"[.,;:!\-]+$", "", description)
    description = re.sub(r"\s+", " ", description).strip()
    if not description:
        description = _default_description(tx_type)

    confidence = "high" if (tx_type and amount) else ("medium" if (tx_type or amount) else "low")

    return ParsedTransaction(tx_type, amount, description or None, confidence, raw)