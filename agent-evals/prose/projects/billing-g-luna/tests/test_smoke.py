from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_and_positive_balance():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 11) == 1
    assert late_fee(33_333, 30) == 667


def test_late_fee_exact_amount():
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_cap_and_nonpositive_balances():
    assert late_fee(200_000, 30) == 4_000
    assert late_fee(0, 30) == 0
    assert late_fee(-1, 30) == 0
