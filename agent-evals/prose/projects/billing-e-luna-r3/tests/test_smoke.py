from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_rounds_up_and_skips_nonpositive_balances():
    assert late_fee(1, 11) == 1
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0


def test_late_fee_grace_period_boundary():
    assert late_fee(1000, 4) == 0
    assert late_fee(1000, 5) == 0
    assert late_fee(1000, 6) == 20


def test_late_fee_exact_cents():
    assert late_fee(80000, 7) == 1600
