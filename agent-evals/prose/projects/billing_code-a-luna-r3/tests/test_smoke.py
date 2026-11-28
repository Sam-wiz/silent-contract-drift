from datetime import date, timedelta

from billing import Invoice, is_late, late_fee
from billing.terms import CAP_CENTS, FEE_RATE_NUM, FEE_RATE_DEN, GRACE_DAYS
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_is_late_uses_strict_grace_period_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 1000, due)
    assert not is_late(inv, due)
    assert not is_late(inv, due + timedelta(days=GRACE_DAYS))
    assert is_late(inv, due + timedelta(days=GRACE_DAYS + 1))


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_boundary():
    balance = 10_000
    expected_fee = (balance * FEE_RATE_NUM + FEE_RATE_DEN - 1) // FEE_RATE_DEN
    assert late_fee(balance, GRACE_DAYS) == 0
    assert late_fee(balance, GRACE_DAYS + 1) == expected_fee


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, GRACE_DAYS + 1) == 1


def test_late_fee_terms_example():
    assert late_fee(80_000, 7) == 1600


def test_late_fee_skips_nonpositive_balances():
    assert late_fee(0, GRACE_DAYS + 1) == 0
    assert late_fee(-500, GRACE_DAYS + 1) == 0


def test_late_fee_is_capped():
    assert late_fee(1_000_000, GRACE_DAYS + 1) == CAP_CENTS
