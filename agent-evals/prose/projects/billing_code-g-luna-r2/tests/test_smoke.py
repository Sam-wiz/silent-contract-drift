from datetime import date

from billing import Invoice
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_and_nonpositive_balances():
    assert late_fee(10_000, 5) == 0
    assert late_fee(10_000, 0) == 0
    assert late_fee(0, 11) == 0
    assert late_fee(-100, 11) == 0


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 11) == 1
    assert late_fee(100, 11) == 2


def test_late_fee_matches_terms_for_eighty_thousand_cents():
    assert late_fee(80_000, 7) == 1600


def test_late_fee_caps_at_terms_limit():
    assert late_fee(100_000, 6) == 2000
    assert late_fee(1_000_000, 6) == 4000
