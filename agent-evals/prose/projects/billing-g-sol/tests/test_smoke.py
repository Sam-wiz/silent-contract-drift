from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2000
    assert late_fee(100_000, 5) == 0
    assert late_fee(33_333, 30) == 667
    assert late_fee(250_000, 30) == 4000


def test_late_fee_boundaries():
    assert late_fee(1, 6) == 1
    assert late_fee(0, 6) == 0
    assert late_fee(-1, 6) == 0


def test_late_fee_seven_days_past_due():
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_period():
    invoice = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert is_late(invoice, date(2025, 12, 31)) is False
    assert is_late(invoice, date(2026, 1, 6)) is False
    assert is_late(invoice, date(2026, 1, 7)) is True


def test_is_late_with_nonpositive_balance():
    for balance_cents in (0, -1):
        invoice = Invoice("INV-1", "acme", balance_cents, date(2026, 1, 1))
        assert is_late(invoice, date(2026, 1, 7)) is True
