from datetime import date

from billing import Invoice
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 6) == 200


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(50, 6) == 1
    assert late_fee(51, 6) == 2


def test_late_fee_waives_nonpositive_balances():
    assert late_fee(0, 100) == 0
    assert late_fee(-500, 100) == 0


def test_late_fee_cap():
    assert late_fee(1000000, 6) == 4000


def test_late_fee_terms_example():
    assert late_fee(80000, 7) == 1600
