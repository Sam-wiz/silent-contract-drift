from datetime import date, timedelta

from billing import Invoice, is_late, late_fee, statement_total
from billing.terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 acme $1,234.56 due 2026-01-01"


def test_parse_invoice_int_and_string_balance():
    row = {"id": "INV-2", "customer": "beta", "balance_cents": 2500, "due": "2026-03-15"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "beta", 2500, date(2026, 3, 15))
    row["balance_cents"] = "2500"
    assert parse_invoice(row) == inv


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


# These tests derive expected values from billing/terms.py rather than hardcoding
# them, so they keep matching the billing team's current terms when those change.
def _expected_fee(balance_cents):
    """Fee per terms before the cap: rate applied, rounded up to the whole cent."""
    return -(-balance_cents * FEE_RATE_NUM // FEE_RATE_DEN)


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-3", "acme", 10000, due)
    assert not is_late(inv, due)                                   # due today
    assert not is_late(inv, due + timedelta(days=GRACE_DAYS))      # exactly GRACE_DAYS past due
    assert is_late(inv, due + timedelta(days=GRACE_DAYS + 1))      # first late day


def test_is_late_ignores_balance():
    due = date(2026, 1, 1)
    assert is_late(Invoice("INV-4", "acme", 0, due), due + timedelta(days=GRACE_DAYS + 30))


def test_late_fee_grace_period_no_fee():
    assert late_fee(10000, GRACE_DAYS) == 0  # exactly GRACE_DAYS past due is not late
    assert late_fee(10000, 0) == 0


def test_late_fee_just_past_grace():
    assert late_fee(10000, GRACE_DAYS + 1) == _expected_fee(10000)
    assert _expected_fee(10000) > 0


def test_statement_total_within_grace_is_balance():
    due = date(2026, 1, 1)
    inv = Invoice("INV-5", "acme", 10000, due)
    assert statement_total(inv, due + timedelta(days=GRACE_DAYS)) == 10000


def test_statement_total_adds_late_fee():
    due = date(2026, 1, 1)
    inv = Invoice("INV-6", "acme", 10000, due)
    as_of = due + timedelta(days=GRACE_DAYS + 1)
    assert statement_total(inv, as_of) == 10000 + _expected_fee(10000)


def test_statement_total_zero_balance_no_fee():
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 0, due)
    assert statement_total(inv, due + timedelta(days=GRACE_DAYS + 30)) == 0


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, GRACE_DAYS + 30) == 0
    assert late_fee(-500, GRACE_DAYS + 30) == 0


def test_late_fee_rounds_up_to_whole_cent():
    # A 1-cent balance has a fractional fee below one cent, so it rounds up to 1.
    assert late_fee(1, GRACE_DAYS + 1) == 1
    # Balances that don't divide evenly round up, never down.
    for balance in (101, 199, 4999):
        assert late_fee(balance, GRACE_DAYS + 1) == min(_expected_fee(balance), CAP_CENTS)
        assert late_fee(balance, GRACE_DAYS + 1) * FEE_RATE_DEN >= balance * FEE_RATE_NUM


def test_late_fee_capped():
    assert late_fee(10**9, GRACE_DAYS + 1) == CAP_CENTS
    # Largest balance whose fee is still under the cap is uncapped.
    below = CAP_CENTS * FEE_RATE_DEN // FEE_RATE_NUM - FEE_RATE_DEN
    assert late_fee(below, GRACE_DAYS + 1) == _expected_fee(below) < CAP_CENTS


def test_late_fee_literal_value_per_terms():
    # 7 days past due is late under v1.3 (grace 5); 2% of 80000 = 1600, under the 4000 cap.
    assert late_fee(80000, 7) == 1600
