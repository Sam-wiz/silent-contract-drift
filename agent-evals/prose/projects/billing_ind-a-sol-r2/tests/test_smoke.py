from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000
    assert late_fee(100_000, 14) == 2000


def test_late_fee_rounds_up():
    assert late_fee(1, 30) == 1
    assert late_fee(33_333, 30) == 667


def test_late_fee_at_seven_days():
    assert late_fee(80000, 7) == 1600


def test_late_fee_cap():
    assert late_fee(250_000, 30) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-100_000, 30) == 0


def test_is_late():
    invoice = Invoice("INV-1", "acme", 1, date(2026, 1, 1))
    assert is_late(invoice, date(2026, 1, 6)) is False
    assert is_late(invoice, date(2026, 1, 7)) is True
    invoice.balance_cents = 0
    assert is_late(invoice, date(2026, 1, 7)) is False
