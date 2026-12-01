from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_and_balance():
    assert late_fee(10_000, 5) == 0
    assert late_fee(10_000, 6) == 200
    assert late_fee(0, 6) == 0
    assert late_fee(-100, 6) == 0


def test_late_fee_rounds_up_and_caps():
    assert late_fee(1, 6) == 1
    assert late_fee(166, 6) == 4
    assert late_fee(1_000_000, 6) == 4_000
    assert late_fee(80000, 7) == 1600


def test_is_late_uses_current_grace_period():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))
    assert is_late(inv, date(2026, 1, 7))
    assert not is_late(inv, date(2025, 12, 31))


def test_statement_total_includes_late_fee_when_owed():
    inv = Invoice("INV-3", "acme", 10_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 10_000
    assert statement_total(inv, date(2026, 1, 7)) == 10_200
