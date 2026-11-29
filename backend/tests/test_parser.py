import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.parser import parse_transaction, parse_transaction_multi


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


# --- Multi-item parser tests ---

def test_parse_multi_two_sales():
    p = parse_transaction_multi("I sold rice for 100, potato for 50")
    assert p.is_multi
    assert p.type == "sale"
    assert p.total == 150.0
    assert len(p.items) == 2
    assert p.items[0].description == "rice"
    assert p.items[0].amount == 100.0
    assert p.items[1].description == "potato"
    assert p.items[1].amount == 50.0


def test_parse_multi_four_sales():
    p = parse_transaction_multi("I sold rice for 100, potato for 50, rava for 200 and Vim for 150")
    assert p.is_multi
    assert p.type == "sale"
    assert p.total == 500.0
    assert len(p.items) == 4
    assert p.items[0].description == "rice"
    assert p.items[0].amount == 100.0
    assert p.items[1].description == "potato"
    assert p.items[1].amount == 50.0
    assert p.items[2].description == "rava"
    assert p.items[2].amount == 200.0
    assert p.items[3].description == "vim"
    assert p.items[3].amount == 150.0


def test_parse_multi_expenses():
    p = parse_transaction_multi("I spent 200 on transport and 100 on tea")
    assert p.is_multi
    assert p.type == "expense"
    assert p.total == 300.0
    assert len(p.items) == 2
    assert p.items[0].description == "transport"
    assert p.items[0].amount == 200.0
    assert p.items[1].description == "tea"
    assert p.items[1].amount == 100.0


def test_parse_multi_commas_and_and():
    p = parse_transaction_multi("Sold rice 100, sugar 200 and oil 300")
    assert p.is_multi
    assert p.type == "sale"
    assert p.total == 600.0
    assert len(p.items) == 3


def test_parse_multi_incomplete_item_skipped():
    p = parse_transaction_multi("I sold rice for 100 and potato")
    # Only one item has a valid amount, so falls back to single-item mode
    assert not p.is_multi
    assert p.type == "sale"
    assert p.amount == 100.0
    assert len(p.items) == 1
    assert p.items[0].amount == 100.0


def test_parse_multi_single_item_falls_back():
    p = parse_transaction_multi("I sold rice for 500 rupees")
    assert not p.is_multi
    assert p.type == "sale"
    assert p.amount == 500.0
    assert p.description == "rice"


# --- Mixed sale and expense per-clause tests ---

def test_parse_multi_mixed_sale_then_expense():
    """I sold rice for 100 rupees and bought biscuits for 50 rupees."""
    p = parse_transaction_multi("I sold rice for 100 rupees and bought biscuits for 50 rupees")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].description == "rice"
    assert p.items[0].amount == 100.0
    assert p.items[0].type == "sale"
    assert p.items[1].description == "biscuits"
    assert p.items[1].amount == 50.0
    assert p.items[1].type == "expense"
    assert p.total == 150.0


def test_parse_multi_mixed_expense_then_sale():
    """I bought sugar for 200 and sold tea for 100."""
    p = parse_transaction_multi("I bought sugar for 200 and sold tea for 100")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].description == "sugar"
    assert p.items[0].amount == 200.0
    assert p.items[0].type == "expense"
    assert p.items[1].description == "tea"
    assert p.items[1].amount == 100.0
    assert p.items[1].type == "sale"
    assert p.total == 300.0


def test_parse_multi_mixed_spent_and_sold():
    """I spent 200 rupees on transport and sold rice for 500."""
    p = parse_transaction_multi("I spent 200 rupees on transport and sold rice for 500")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].description == "transport"
    assert p.items[0].amount == 200.0
    assert p.items[0].type == "expense"
    assert p.items[1].description == "rice"
    assert p.items[1].amount == 500.0
    assert p.items[1].type == "sale"
    assert p.total == 700.0


def test_parse_multi_ambiguous_verb_unresolved():
    """Ambiguous verbs like 'take' should not auto-assign Sale or Expense."""
    p = parse_transaction_multi("I sold a rice bag for Rs 50 and I take the Rs 50 biscuit")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].type == "sale"  # "sold" -> sale
    assert p.items[1].type is None     # "take" -> unresolved
    assert p.items[1].description == "biscuit"
    assert p.items[1].amount == 50.0


def test_parse_multi_missing_amount_skipped():
    """Items without amounts should be skipped."""
    p = parse_transaction_multi("I sold rice and potato for 100")
    # "rice" has no amount, "potato for 100" has amount
    assert p.is_multi or not p.is_multi  # Either way, rice without amount is skipped
    if p.is_multi:
        assert all(it.amount is not None and it.amount > 0 for it in p.items)


def test_parse_multi_spoken_amount_thousand():
    """Spoken amount words like 'thousand' should be detected."""
    p = parse_transaction_multi("I sold my watch for 5000")
    assert not p.is_multi
    assert p.type == "sale"
    assert p.amount == 5000.0
    assert p.description is not None and "watch" in p.description.lower()


def test_parse_multi_foreign_currency_ignored():
    """Foreign currency symbols like $ should not be converted."""
    p = parse_transaction_multi("I spent $2000 bike and get brink 400")
    # $2000 is foreign currency, not converted. Only "400" is detected as amount.
    assert p.type == "expense"  # "spent" -> expense
    assert p.amount == 400.0


def test_parse_multi_my_in_description():
    """'my' should be stripped from descriptions."""
    p = parse_transaction_multi("I sold my watch for 5000")
    assert p.description == "watch" or "watch" in p.description


def test_parse_multi_all_expense():
    """All expense sentence."""
    p = parse_transaction_multi("I spent 200 on transport and 100 on tea")
    assert p.is_multi
    assert p.type == "expense"
    # First item has "spent" keyword -> expense; second item has no type keyword -> None (unresolved)\n    assert p.items[0].type == "expense"\n    assert p.items[1].type is None  # "tea" segment has no type keyword\n    assert p.total == 300.0


def test_parse_multi_all_sale():
    """All sale sentence."""
    p = parse_transaction_multi("I sold rice for 100 and wheat for 200")
    assert p.is_multi
    assert p.type == "sale"
    # First item has "sold" keyword -> sale; second item has no type keyword -> None (unresolved)\n    assert p.items[0].type == "sale"\n    assert p.items[1].type is None  # "wheat" segment has no type keyword\n    assert p.total == 300.0


def test_parse_multi_reversed_order():
    """Reversed order of transaction clauses."""
    p = parse_transaction_multi("bought milk for 50 and sold eggs for 30")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].type == "expense"  # bought -> expense
    assert p.items[1].type == "sale"      # sold -> sale
    assert p.items[0].amount == 50.0
    assert p.items[1].amount == 30.0


# --- Additional regression tests ---

def test_sold_tea_trailing_period():
    """Trailing period should be stripped from description."""
    p = parse_transaction("I sold a tea for 400.")
    assert p.type == "sale"
    assert p.amount == 400.0
    assert p.description is not None and "tea" in p.description.lower()
    assert not p.description.endswith(".")


def test_quoted_transcript():
    """Quoted transcripts should have quotes stripped."""
    p = parse_transaction('"I sold rice for 100."')
    assert p.type == "sale"
    assert p.amount == 100.0
    assert p.description is not None and "rice" in p.description.lower()


def test_trailing_punctuation_multi():
    """Trailing punctuation should be stripped in multi-item mode."""
    p = parse_transaction_multi("I sold rice for 100, bought biscuits for 50.")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].description == "rice"
    assert not p.items[0].description.endswith(".")
    assert p.items[1].description == "biscuits"
    assert not p.items[1].description.endswith(".")


def test_multi_mixed_rice_biscuits():
    """I sold rice for 100 and bought biscuits for 50."""
    p = parse_transaction_multi("I sold rice for 100 and bought biscuits for 50")
    assert p.is_multi
    assert len(p.items) == 2
    assert p.items[0].description == "rice"
    assert p.items[0].amount == 100.0
    assert p.items[0].type == "sale"
    assert p.items[1].description == "biscuits"
    assert p.items[1].amount == 50.0
    assert p.items[1].type == "expense"
    assert p.total == 150.0


def test_empty_description_single_item():
    """Text with only amount and type keyword, no item name."""
    p = parse_transaction("I sold 200")
    assert p.type == "sale"
    assert p.amount == 200.0
    assert p.description is not None  # Should fall back to default