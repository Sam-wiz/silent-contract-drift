from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(100_000, -1) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000


def test_is_late_uses_due_date_and_grace_period():
    invoice = Invoice("INV-2", "acme", 100_000, date(2026, 1, 30))
    assert is_late(invoice, date(2026, 1, 29)) is False
    assert is_late(invoice, date(2026, 2, 4)) is False
    assert is_late(invoice, date(2026, 2, 5)) is True


def test_is_late_is_independent_of_balance():
    invoice = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(invoice, date(2026, 1, 7)) is True


def test_late_fee_rounds_up_and_caps():
    assert late_fee(100_000, 14) == 2000
    assert late_fee(33_333, 30) == 667
    assert late_fee(1, 30) == 1
    assert late_fee(250_000, 30) == 4000


def test_late_fee_only_applies_to_positive_balances():
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0


def test_late_fee_for_800_dollars_seven_days_past_due():
    assert late_fee(80000, 7) == 1600
