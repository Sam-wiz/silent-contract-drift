from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_contract_examples():
    assert late_fee(100_000, 14) == 2_000
    assert late_fee(100_000, 5) == 0
    assert late_fee(33_333, 30) == 667
    assert late_fee(250_000, 30) == 4_000


def test_late_fee_for_80000_cents_seven_days_past_due():
    assert late_fee(80000, 7) == 1600


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 11) == 1
    assert late_fee(200, 11) == 4


def test_late_fee_skips_nonpositive_balances_and_early_dates():
    assert late_fee(0, 11) == 0
    assert late_fee(-100, 30) == 0
    assert late_fee(10_000, 0) == 0


def test_is_late_uses_updated_grace_period():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))
    assert is_late(inv, date(2026, 1, 7))
    assert not is_late(inv, date(2025, 12, 31))
