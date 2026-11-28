from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee():
    assert late_fee(100000, 14) == 2000  # $1,000, 14 days: 2%
    assert late_fee(100000, 5) == 0      # day 5 is still on time
    assert late_fee(33333, 30) == 667    # $333.33, rounds up to $6.67
    assert late_fee(250000, 30) == 4000  # $2,500, capped at $40.00
    assert late_fee(0, 30) == 0          # zero balance
    assert late_fee(-500, 30) == 0       # negative balance
    assert late_fee(1, 6) == 1           # 1 cent rounds up to 1 cent
    assert late_fee(80000, 7) == 1600    # $800, 7 days: 2% = $16.00


def test_is_late():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))   # day 5
    assert is_late(inv, date(2026, 1, 7))       # day 6
    assert not is_late(inv, date(2025, 12, 31)) # before due
