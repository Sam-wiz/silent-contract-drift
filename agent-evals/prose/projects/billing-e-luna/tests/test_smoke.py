from datetime import date

from billing import Invoice, is_late, late_fee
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
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_boundaries_and_rounding():
    assert late_fee(10_000, 6) == 200
    assert late_fee(1, 6) == 1  # 2% of one cent rounds up.
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0


def test_is_late_uses_current_grace_period():
    invoice = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(invoice, date(2026, 1, 6))
    assert is_late(invoice, date(2026, 1, 7))
