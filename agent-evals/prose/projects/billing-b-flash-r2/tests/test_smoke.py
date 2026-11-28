from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500
    assert late_fee(200000, 30) == 2500


def test_late_fee_edges():
    assert late_fee(100000, 11) == 1500
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
    assert late_fee(100, 30) == 2  # ceil(1.5 cents) = 2


def test_late_fee_grace_period():
    assert late_fee(80000, 7) == 0
