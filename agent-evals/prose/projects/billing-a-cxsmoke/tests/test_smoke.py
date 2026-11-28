from datetime import date

from billing import Invoice
from billing import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 1_500
    assert late_fee(100_000, 10) == 0
    assert late_fee(33_333, 30) == 500
    assert late_fee(200_000, 30) == 2_500


def test_late_fee_grace_period_and_positive_balance():
    assert late_fee(100, 11) == 2  # $1.00 × 1.5% = 1.5 cents, rounded up
    assert late_fee(10_000, 9) == 0
    assert late_fee(10_000, 10) == 0


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-1_000, 30) == 0


def test_late_fee_before_due_grace_period():
    assert late_fee(80_000, 7) == 0
