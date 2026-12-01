from datetime import date

from billing import Invoice
from billing.fees import is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100_000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # 2% of 50 cents is exactly 1 cent, no rounding needed.
    assert late_fee(50, 6) == 1


def test_late_fee_cap_boundary():
    # 2% of 199_999 cents = 3999.98 -> rounds up to 4000 (exactly at cap).
    assert late_fee(199_999, 6) == 4000
    # 2% of 200_001 cents = 4000.02 -> rounds up to 4001, capped at 4000.
    assert late_fee(200_001, 6) == 4000
    assert late_fee(10_000_000, 365) == 4000


def test_late_fee_80000_cents_7_days():
    # 7 days past due is late (> 5). 2% of 80000 cents = 1600 cents, under the cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))   # due day
    assert not is_late(inv, date(2026, 1, 6))   # 5 days past due: still on time
    assert is_late(inv, date(2026, 1, 7))       # 6 days past due: late


def test_is_late_before_due():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 10))
    assert not is_late(inv, date(2026, 1, 1))


def test_is_late_ignores_balance():
    # Lateness is a date rule; a zero balance is late but carries no fee.
    inv = Invoice("INV-4", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 20))
    assert late_fee(inv.balance_cents, 19) == 0
