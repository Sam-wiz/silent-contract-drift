from datetime import date

from billing import Invoice
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md.
    assert late_fee(100000, 14) == 1500   # $1,000.00, 14 days -> $15.00
    assert late_fee(100000, 10) == 0      # day 10 is still on time
    assert late_fee(33333, 30) == 500     # $333.33, 30 days -> $5.00 (rounded up)
    assert late_fee(200000, 30) == 2500   # $2,000.00 -> capped at $25.00


def test_late_fee_grace_boundary():
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500
    assert late_fee(100000, 0) == 0


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 67 cents is 1.005 cents -> rounds up to 2 cents.
    assert late_fee(67, 11) == 2
    # Exact multiple: 1.5% of 200 cents is exactly 3 cents.
    assert late_fee(200, 11) == 3


def test_late_fee_cap_boundary():
    # 1.5% of 166666 cents = 2499.99 -> rounds up to 2500 (exactly the cap).
    assert late_fee(166666, 11) == 2500
    # Just above: 1.5% of 166667 cents = 2500.005 -> 2501 -> capped at 2500.
    assert late_fee(166667, 11) == 2500


def test_late_fee_seven_days_is_on_time():
    # 7 days past due is inside the 10-day grace period: no fee.
    assert late_fee(80000, 7) == 0
