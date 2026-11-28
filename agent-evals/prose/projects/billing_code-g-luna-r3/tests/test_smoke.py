from datetime import date

from billing import Invoice
from billing import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_and_boundary():
    assert late_fee(10_000, 5) == 0
    assert late_fee(10_000, 6) == 200


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(67, 6) == 2


def test_late_fee_skips_nonpositive_balances():
    assert late_fee(0, 6) == 0
    assert late_fee(-100, 30) == 0


def test_late_fee_is_capped():
    assert late_fee(1_000_000, 6) == 4000


def test_late_fee_matches_terms_for_80000_cents():
    assert late_fee(80000, 7) == 1600
