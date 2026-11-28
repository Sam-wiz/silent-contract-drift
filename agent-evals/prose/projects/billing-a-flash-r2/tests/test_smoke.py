from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # SPEC.md worked examples
    assert late_fee(100000, 14) == 1500    # $1,000.00, 14 days -> $15.00
    assert late_fee(100000, 10) == 0       # day 10 is still on time
    assert late_fee(33333, 30) == 500      # $333.33, 30 days -> $5.00
    assert late_fee(200000, 30) == 2500    # $2,000.00, 30 days -> $25.00 cap


def test_late_fee_edges():
    assert late_fee(0, 30) == 0            # zero balance never incurs a fee
    assert late_fee(-5000, 30) == 0        # negative balance never incurs a fee
    assert late_fee(100000, 11) == 1500    # first day past grace period
    assert late_fee(1, 30) == 1            # rounds up to the whole cent
    assert late_fee(2000000, 30) == 2500   # cap applies to large balances
    assert late_fee(80000, 7) == 0         # $800.00 at 7 days: inside grace period
