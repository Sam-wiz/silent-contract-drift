from datetime import date

from billing import Invoice
from billing import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(80000, 7) == 1600


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(33333, 30) == 667


def test_late_fee_cap_and_nonpositive_balance():
    assert late_fee(250000, 30) == 4000
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0
