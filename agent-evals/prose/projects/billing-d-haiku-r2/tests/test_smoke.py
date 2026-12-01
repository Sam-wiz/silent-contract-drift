from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md (v1.3), "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 50 cents is exactly 1 cent.
    assert late_fee(50, 6) == 1
    # 2% of 51 cents is 1.02 cents -> rounds up to 2 cents.
    assert late_fee(51, 6) == 2


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000    # 2% is exactly the cap
    assert late_fee(200001, 6) == 4000    # just above: capped
    assert late_fee(10**9, 365) == 4000


def test_late_fee_800_at_7_days():
    # $800.00, 7 days past due: 2% is exactly $16.00 (under the $40.00 cap).
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_boundary():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))       # day 6: late


def test_statement_total():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000          # grace: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000         # day 14: +$20.00
    big = Invoice("INV-2", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 2, 1)) == 254000          # capped at $40.00
    credit = Invoice("INV-3", "acme", -500, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -500         # no fee on credit
