from datetime import date

from billing import Invoice, is_late
from billing import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000
    assert late_fee(80000, 7) == 1600


def test_late_fee_rounds_up_to_a_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(1001, 6) == 21


def test_late_fee_cap():
    assert late_fee(250_000, 30) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-1000, 30) == 0


def test_is_late_uses_five_day_grace_period():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))
    assert is_late(inv, date(2026, 1, 7))


