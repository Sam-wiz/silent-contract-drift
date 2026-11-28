from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000 @ 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # day 5 still on time
    assert late_fee(33333, 30) == 667     # $333.33 -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500 -> $40.00 cap


def test_late_fee_grace_and_cap_edges():
    assert late_fee(100000, 6) == 2000    # first late day
    assert late_fee(100000, 0) == 0       # not yet due
    assert late_fee(200000, 30) == 4000   # 2% = $40.00 exactly
    assert late_fee(250000, 30) == 4000   # over the cap
    assert late_fee(101, 6) == 3          # 2% of $1.01 = 2.02 cents -> rounds up to 3


def test_late_fee_exact_cents():
    assert late_fee(80000, 7) == 1600   # $800.00, 7 days late -> 2% = $16.00


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0
