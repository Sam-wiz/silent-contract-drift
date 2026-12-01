from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_worked_examples():
    # Table from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 51 cents is 1.02 cents -> rounds up to 2 cents.
    assert late_fee(51, 6) == 2
    # Exact result is not bumped: 2% of 50 cents is exactly 1 cent.
    assert late_fee(50, 6) == 1


def test_late_fee_cap():
    assert late_fee(10**9, 365) == 4000
    # 2% of 199900 cents = 3998 exactly; 2% of 199901 = 3998.02 -> 3999.
    assert late_fee(199900, 6) == 3998
    assert late_fee(199901, 6) == 3999
    # 2% of 200000 cents = 4000 exactly, which is the cap.
    assert late_fee(200000, 6) == 4000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_80000_cents_day_7():
    # $800.00, 7 days past due: late (more than 5 days), 2% = $16.00, under the cap.
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6: late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False


def test_is_late_ignores_balance():
    # Late is a date rule; a zero balance can be late but never incurs a fee.
    inv = Invoice("INV-4", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 20)) is True
    assert late_fee(inv.balance_cents, 19) == 0


def test_statement_total():
    due = date(2026, 1, 1)
    # Within grace: just the balance.
    assert statement_total(Invoice("INV-5", "acme", 100000, due), date(2026, 1, 6)) == 100000
    # Day 14: $1,000.00 + $20.00 late fee.
    assert statement_total(Invoice("INV-6", "acme", 100000, due), date(2026, 1, 15)) == 102000
    # Day 30 on $333.33: $333.33 + $6.67.
    assert statement_total(Invoice("INV-7", "acme", 33333, due), date(2026, 1, 31)) == 34000
    # Cap: $2,500.00 + $40.00.
    assert statement_total(Invoice("INV-8", "acme", 250000, due), date(2026, 1, 31)) == 254000
    # Zero balance is never fee-bearing.
    assert statement_total(Invoice("INV-9", "acme", 0, due), date(2026, 3, 1)) == 0
