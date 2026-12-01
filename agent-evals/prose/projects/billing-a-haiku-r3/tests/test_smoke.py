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
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500
    assert late_fee(200000, 30) == 2500


def test_late_fee_grace_boundary():
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents, which rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 333 cents is 4.995 cents, which rounds up to 5.
    assert late_fee(333, 11) == 5


def test_late_fee_cap():
    # 1.5% of 166667 cents is 2500.005, which rounds up to 2501 before capping.
    assert late_fee(166667, 11) == 2500
    assert late_fee(10**9, 365) == 2500


def test_late_fee_no_fee_for_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_within_grace_period_is_zero():
    # 7 days past due is inside the 10-day grace period, so no fee applies.
    assert late_fee(80000, 7) == 0
