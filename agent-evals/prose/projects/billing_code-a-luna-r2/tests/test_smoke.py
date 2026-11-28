from datetime import date

from billing import Invoice
from billing import late_fee
from billing.terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_is_inclusive():
    assert late_fee(10_000, GRACE_DAYS) == 0
    assert late_fee(10_000, GRACE_DAYS + 1) == 200


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, GRACE_DAYS + 1) == 1
    assert late_fee(101, GRACE_DAYS + 1) == 3


def test_late_fee_skips_nonpositive_balances():
    assert late_fee(0, GRACE_DAYS + 1) == 0
    assert late_fee(-100, GRACE_DAYS + 1) == 0


def test_late_fee_is_capped():
    assert late_fee(1_000_000, GRACE_DAYS + 1) == CAP_CENTS


def test_late_fee_matches_current_terms_example():
    assert late_fee(80000, 7) == 1600
