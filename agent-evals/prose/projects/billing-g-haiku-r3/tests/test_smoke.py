from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Worked examples from docs/SPEC.md (v1.3), "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250_000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_80000_7_days():
    # $800.00, 7 days past due (late): 2% of 80000 cents = 1600 cents = $16.00.
    assert late_fee(80_000, 7) == 1600


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2


def test_late_fee_cap():
    assert late_fee(200_001, 6) == 4000    # 2% is 4000.02 cents -> capped
    assert late_fee(10_000_000, 365) == 4000


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6: late


def test_statement_total():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 100_000            # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100_000            # day 5: grace
    assert statement_total(inv, date(2026, 1, 15)) == 102_000           # day 14: +$20.00
    big = Invoice("INV-5", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254_000           # day 30: fee capped at $40.00
    neg = Invoice("INV-6", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(neg, date(2026, 2, 1)) == -5_000             # credit: no fee


def test_is_late_before_due():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0
