import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.parser import parse_transaction


def test_sale_entry():
    p = parse_transaction("I sold rice for 500 rupees")
    assert p.type == "sale"
    assert p.amount == 500.0
    assert p.description is not None and "rice" in p.description.lower()
    assert p.confidence == "high"
    assert p.raw == "I sold rice for 500 rupees"


def test_expense_entry():
    p = parse_transaction("I spent 200 rupees on transport")
    assert p.type == "expense"
    assert p.amount == 200.0
    assert p.description is not None and "transport" in p.description.lower()
    assert p.confidence == "high"


def test_earned_is_sale():
    p = parse_transaction("earned 300 from vegetables")
    assert p.type == "sale"
    assert p.amount == 300.0


def test_paid_is_expense():
    p = parse_transaction("paid 120 for milk")
    assert p.type == "expense"
    assert p.amount == 120.0


def test_amount_with_rupee_symbol():
    p = parse_transaction("sold onions for ₹1,250")
    assert p.amount == 1250.0


def test_amount_before_currency_word():
    p = parse_transaction("I paid 99 rs for soap")
    assert p.type == "expense"
    assert p.amount == 99.0


def test_unknown_text_low_confidence():
    p = parse_transaction("good morning")
    assert p.type is None
    assert p.amount is None
    assert p.confidence == "low"


# --- New parser variations ---

def test_sold_amount_only():
    """I sold 200 — amount without item name, default description."""
    p = parse_transaction("I sold 200")
    assert p.type == "sale"
    assert p.amount == 200.0
    assert p.description is not None


def test_misspelled_rupes():
    """rupes is a common misspelling of rupees."""
    p = parse_transaction("i sold 200 rupes")
    assert p.type == "sale"
    assert p.amount == 200.0


def test_bought_is_expense():
    p = parse_transaction("bought stock for 1000 rupees")
    assert p.type == "expense"
    assert p.amount == 1000.0


def test_sold_rupees_no_item():
    p = parse_transaction("Sold 500 rupees")
    assert p.type == "sale"
    assert p.amount == 500.0
    assert p.description is not None


def test_misspelled_rupes_default_description():
    """When description cannot be extracted, fall back to Sale/Expense."""
    p = parse_transaction("i sold 200 rupes")
    assert p.type == "sale"
    assert p.description == "Sale"


def test_expense_default_description():
    p = parse_transaction("paid 150")
    assert p.type == "expense"
    assert p.amount == 150.0
    assert p.description == "Expense"


def test_collected_is_sale():
    p = parse_transaction("collected 750 from customer")
    assert p.type == "sale"
    assert p.amount == 750.0


def test_rs_shorthand():
    p = parse_transaction("sold tea for rs 25")
    assert p.type == "sale"
    assert p.amount == 25.0


def test_decimal_amount():
    p = parse_transaction("spent 99.50 on snacks")
    assert p.type == "expense"
    assert p.amount == 99.5


# --- Amount-before-type phrases ---

def test_amount_then_sale():
    p = parse_transaction("100 rupees sale")
    assert p.type == "sale"
    assert p.amount == 100.0


def test_amount_then_expense():
    p = parse_transaction("50 rupees expense")
    assert p.type == "expense"
    assert p.amount == 50.0


def test_number_only_returns_amount_no_type():
    p = parse_transaction("100")
    assert p.type is None
    assert p.amount == 100.0


def test_word_only_returns_low_confidence():
    p = parse_transaction("rice")
    assert p.type is None
    assert p.amount is None
    assert p.confidence == "low"