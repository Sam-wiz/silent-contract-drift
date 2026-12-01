from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md, "Late fees".
    assert late_fee(100000, 14) == 1500   # $1,000.00, 14 days -> $15.00
    assert late_fee(100000, 10) == 0      # $1,000.00, 10 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 500     # $333.33, 30 days -> $5.00
    assert late_fee(200000, 30) == 2500   # $2,000.00, 30 days -> $25.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 67 cents is 1.005 cents -> rounds up to 2 cents.
    assert late_fee(67, 11) == 2
    # Exact result, no rounding: 1.5% of 20000 cents = 300 cents.
    assert late_fee(20000, 11) == 300


def test_late_fee_cap():
    assert late_fee(166667, 11) == 2500   # just above the cap threshold
    assert late_fee(10**9, 365) == 2500


def test_late_fee_within_grace_is_zero():
    # $800.00, 7 days past due: inside the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0
