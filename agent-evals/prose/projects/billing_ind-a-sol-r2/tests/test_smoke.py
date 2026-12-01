from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(100_000, -1) == 0
    assert late_fee(80000, 7) == 0
    assert late_fee(100_000, 10) == 0
    assert late_fee(100_000, 11) == 1500
    assert late_fee(100_000, 14) == 1500


def test_late_fee_rounds_up():
    assert late_fee(1, 30) == 1
    assert late_fee(33_333, 30) == 500


def test_late_fee_cap():
    assert late_fee(200_000, 30) == 2500


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-100_000, 30) == 0
