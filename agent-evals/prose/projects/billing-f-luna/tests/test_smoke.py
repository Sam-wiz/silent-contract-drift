from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_examples():
    assert late_fee(100_000, 14) == 2_000
    assert late_fee(100_000, 5) == 0
    assert late_fee(33_333, 30) == 667
    assert late_fee(250_000, 30) == 4_000


def test_late_fee_boundaries_and_rounding():
    assert late_fee(1, 11) == 1  # Positive fractional-cent fee rounds up.
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0
    assert late_fee(10_000, 6) == 200  # Exactly $2.00.


def test_late_fee_for_80000_cents_after_seven_days():
    assert late_fee(80_000, 7) == 1_600
