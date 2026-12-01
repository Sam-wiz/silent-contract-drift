from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_boundary():
    # Terms v1.3: late only when MORE than 5 days past due.
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 6) == 200


def test_late_fee_rate_and_rounding_up():
    # Terms v1.3: 2% of balance, rounded up to the whole cent.
    assert late_fee(10000, 30) == 200       # exact 2%
    assert late_fee(1001, 30) == 21         # 20.02 cents -> rounds up to 21
    assert late_fee(1, 30) == 1             # 0.02 cents -> rounds up to 1


def test_late_fee_cap():
    # Terms v1.3: capped at 4000 cents.
    assert late_fee(199999, 30) == 4000     # 3999.98 cents -> 4000, at cap
    assert late_fee(200001, 30) == 4000     # 4000.02 cents -> 4001, capped
    assert late_fee(10_000_000, 30) == 4000


def test_late_fee_80000_cents_7_days():
    # Terms v1.3: 7 days is past the 5-day grace; 2% of 80000 is exactly 1600.
    assert late_fee(80000, 7) == 1600


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0
