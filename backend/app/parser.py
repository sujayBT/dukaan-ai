"""Simple local rule-based transaction parser.

This is NOT an AI model. It uses keyword matching and regular expressions to
extract the transaction type, amount and description from free-text input.
"""

import re
from dataclasses import dataclass, field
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

# Ambiguous verbs -- do not auto-assign Sale or Expense.
AMBIGUOUS_VERBS = {"take", "get", "got", "bring", "brought", "have", "had"}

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

# Amount words (spoken numbers) that should be treated as amounts, not descriptions.
AMOUNT_WORDS = {
    "thousand": 1000,
    "thousands": 1000,
    "hundred": 100,
    "hundreds": 100,
    "lakh": 100000,
    "lakhs": 100000,
    "crore": 10000000,
    "crores": 10000000,
}

# Foreign currency symbols -- we do NOT convert them.
FOREIGN_CURRENCY_SYMBOLS = {"$", "\u20ac", "\u00a3", "\u00a5", "usd", "eur", "gbp", "jpy"}

# Matches amounts with or without a currency symbol/word, e.g. "500", "₹1,250",
# "200 rupees", "rs 99", "200 rupes".
# Longer currency words are listed first so they win over shorter prefixes (e.g.
# "rupes" before "r"). Word boundaries prevent "r" matching inside words like
# "for".
AMOUNT_RE = re.compile(
    r"(?:₹|\b(?:rupaye?|rupees?|rupes?|rs\.?|r\.?|inr))\s*(\d[\d,]*(?:\.\d+)?)"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(?:₹|\b(?:rupaye?|rupees?|rupes?|rs\.?|r\.?|inr))",
    re.IGNORECASE,
)
PLAIN_NUMBER_RE = re.compile(r"\b(\d[\d,]*(?:\.\d+)?)\b")

# Matches spoken amount words like "five thousand", "two hundred".
SPOKEN_AMOUNT_RE = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\\s+("
    + "|".join(AMOUNT_WORDS.keys()) +
    r")\b",
    re.IGNORECASE,
)

# Splits multi-item sentences on commas and the word "and".
SEGMENT_SPLIT_RE = re.compile(r"\s*(?:,|\band\b)\s*")

# Filler words that are removed from descriptions.
FILLER_WORDS = {"for", "on", "at", "in", "a", "an", "the", "some", "from"}

# Connector words at the start of a segment that are not part of the product name.
CONNECTOR_WORDS = {"and", "i", "i ", "and i", "and i ", "then", "but"}


def _clean_description(desc: str) -> str:
    """Clean up a parsed description: remove quotes, trailing punctuation, connectors."""
    # Remove surrounding quotation marks (both straight and curly).
    desc = desc.strip()
    if (desc.startswith('"') and desc.endswith('"')) or (desc.startswith('"') and desc.endswith('"')):
        desc = desc[1:-1].strip()
    if (desc.startswith("\u201c") and desc.endswith("\u201d")) or (desc.startswith("\u2018") and desc.endswith("\u2019")):
        desc = desc[1:-1].strip()

    # Remove connector words at the start (e.g. "and i", "i", "and").
    changed = True
    while changed:
        changed = False
        lowered = desc.lower()
        for cw in sorted(CONNECTOR_WORDS, key=len, reverse=True):
            if lowered.startswith(cw) and (len(cw) == len(desc) or desc[len(cw)] in " ,.-"):
                desc = desc[len(cw):].strip()
                changed = True
                break

    # Remove trailing punctuation.
    desc = re.sub(r"[.,;:!-]+$", "", desc)
    # Collapse whitespace.
    desc = re.sub(r"\s+", " ", desc).strip()
    return desc


def _to_amount(text: str) -> float:
    return float(text.replace(",", ""))


def _default_description(tx_type: Optional[str]) -> str:
    if tx_type == "sale":
        return "Sale"
    if tx_type == "expense":
        return "Expense"
    return "Transaction"


def _extract_amount_and_description(segment: str) -> tuple[Optional[float], str]:
    """Extract (amount, description) from a single item segment."""
    lowered = segment.lower()

    # Try to find an amount with currency word first.
    amount_match = AMOUNT_RE.search(lowered)
    amount: Optional[float] = None
    desc = segment

    if amount_match:
        amount = _to_amount(amount_match.group(1) or amount_match.group(2))
        # Remove the matched amount span from the description.
        desc = desc[: amount_match.start()] + desc[amount_match.end():]
    else:
        # Try spoken amount word (e.g. "5 thousand", "two hundred").
        spoken_match = SPOKEN_AMOUNT_RE.search(lowered)
        if spoken_match:
            num_text = spoken_match.group(1)
            word_text = spoken_match.group(2).lower()
            num_map = {
                "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            }
            num = num_map.get(num_text, int(num_text))
            amount = num * AMOUNT_WORDS[word_text]
            desc = desc[: spoken_match.start()] + desc[spoken_match.end():]
        else:
            # Fall back to a plain number, but skip if preceded by foreign currency.
            plain = None
            for m in PLAIN_NUMBER_RE.finditer(lowered):
                start = m.start()
                preceding = lowered[max(0, start - 3):start]
                if not any(fc in preceding for fc in FOREIGN_CURRENCY_SYMBOLS):
                    plain = m
                    break
            if plain is not None:
                amount = _to_amount(plain.group(1))
                desc = desc[: plain.start()] + desc[plain.end():]

    # Clean up the description: remove keywords, fillers, then quotes/connectors/punctuation.
    desc = re.sub(r"^(i|i\s+)\s*", "", desc, flags=re.IGNORECASE)
    for cw in CURRENCY_WORDS:
        desc = re.sub(rf"\b{re.escape(cw)}\b", " ", desc, flags=re.IGNORECASE)
    for kw in SALE_KEYWORDS | EXPENSE_KEYWORDS | AMBIGUOUS_VERBS:
        desc = re.sub(rf"\b{re.escape(kw)}\b", " ", desc, flags=re.IGNORECASE)
    for fc in FOREIGN_CURRENCY_SYMBOLS:
        desc = re.sub(rf"\b{re.escape(fc)}\b", " ", desc, flags=re.IGNORECASE)
    for fw in FILLER_WORDS:
        desc = re.sub(rf"\b{re.escape(fw)}\b", " ", desc, flags=re.IGNORECASE)
    desc = _clean_description(desc)

    return amount, desc



def _segment_type(segment: str) -> Optional[str]:
    """Determine sale/expense type from keywords within a single segment.

    Returns None if the segment contains ambiguous or no type keywords.
    """
    lowered = segment.lower()
    words = lowered.split()

    sale_hits = [w for w in SALE_KEYWORDS if w in words]
    expense_hits = [w for w in EXPENSE_KEYWORDS if w in words]

    if not sale_hits and not expense_hits:
        return None

    if sale_hits and expense_hits:
        sale_pos = min(lowered.find(w) for w in sale_hits)
        expense_pos = min(lowered.find(w) for w in expense_hits)
        return "sale" if sale_pos <= expense_pos else "expense"

    if sale_hits:
        return "sale"
    if expense_hits:
        return "expense"

    return None


@dataclass
class ParsedItem:
    description: str
    amount: float
    type: Optional[str] = None


@dataclass
class ParsedTransaction:
    type: Optional[str]
    amount: Optional[float]
    description: Optional[str]
    confidence: str
    raw: str
    items: list[ParsedItem] = field(default_factory=list)
    total: Optional[float] = None
    is_multi: bool = False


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
    spoken_match = None
    if amount_match:
        amount = _to_amount(amount_match.group(1) or amount_match.group(2))
    else:
        spoken_match = SPOKEN_AMOUNT_RE.search(lowered)
        if spoken_match:
            num_text = spoken_match.group(1)
            word_text = spoken_match.group(2).lower()
            num_map = {
                "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            }
            num = num_map.get(num_text, int(num_text))
            amount = num * AMOUNT_WORDS[word_text]
        else:
            plain = None
            for m in PLAIN_NUMBER_RE.finditer(lowered):
                start = m.start()
                preceding = lowered[max(0, start - 3):start]
                if not any(fc in preceding for fc in FOREIGN_CURRENCY_SYMBOLS):
                    plain = m
                    break
            if plain is not None:
                amount = _to_amount(plain.group(1))

    description = raw
    # Remove the matched amount span from the description. When AMOUNT_RE
    # matched (currency word present) use its span; otherwise fall back to the
    # plain-number match span.
    if amount_match:
        description = description[: amount_match.start()] + description[amount_match.end() :]
    elif spoken_match:
        description = description[: spoken_match.start()] + description[spoken_match.end() :]
    elif plain:
        description = description[: plain.start()] + description[plain.end() :]
    # Clean up the description: remove keywords, fillers, then quotes/connectors/punctuation.
    description = re.sub(r"^(i|i\s+)\s*", "", description, flags=re.IGNORECASE)
    # Remove currency words too so they don't leak into the description.
    for cw in CURRENCY_WORDS:
        description = re.sub(rf"\b{re.escape(cw)}\b", " ", description, flags=re.IGNORECASE)
    for kw in SALE_KEYWORDS | EXPENSE_KEYWORDS:
        description = re.sub(rf"\b{re.escape(kw)}\b", " ", description, flags=re.IGNORECASE)
    description = re.sub(r"\b(for|on|at|in|a|an|the|some)\b", " ", description, flags=re.IGNORECASE)
    description = _clean_description(description)
    if not description:
        description = _default_description(tx_type)

    confidence = "high" if (tx_type and amount) else ("medium" if (tx_type or amount) else "low")

    return ParsedTransaction(tx_type, amount, description or None, confidence, raw)


def parse_transaction_multi(text: str) -> ParsedTransaction:
    """Parse free text into multiple items using heuristics.

    Splits the sentence on commas and the word "and", then extracts an
    (amount, description) pair from each segment. Returns a structured result
    with all items and their total.

    If only one item is detected, falls back to the single-item parser for
    full backward compatibility.
    """
    raw = text.strip()
    lowered = raw.lower()

    # Detect transaction type from the whole sentence.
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

    # Split into segments on commas and "and".
    raw_segments = SEGMENT_SPLIT_RE.split(lowered)

    items: list[ParsedItem] = []
    for seg in raw_segments:
        seg = seg.strip()
        if not seg:
            continue
        amount, desc = _extract_amount_and_description(seg)
        # Skip segments with no amount (incomplete items).
        if amount is None or amount <= 0:
            continue
        if not desc:
            desc = "Item"
        item_type = _segment_type(seg)
        items.append(ParsedItem(description=desc, amount=amount, type=item_type))

    total = sum(it.amount for it in items) if items else None

    if not items:
        # No items detected — fall back to single-item parser.
        return parse_transaction(text)

    if len(items) == 1:
        # Single item — return via the existing parser for full compatibility.
        single = parse_transaction(text)
        return ParsedTransaction(
            type=single.type,
            amount=single.amount,
            description=single.description,
            confidence=single.confidence,
            raw=single.raw,
            items=[ParsedItem(description=single.description or "Transaction", amount=single.amount or 0.0, type=single.type)],
            total=single.amount,
            is_multi=False,
        )

    confidence = "high" if (tx_type and items) else ("medium" if (tx_type or items) else "low")

    return ParsedTransaction(
        type=tx_type,
        amount=total,
        description=f"{len(items)} items",
        confidence=confidence,
        raw=raw,
        items=items,
        total=total,
        is_multi=True,
    )