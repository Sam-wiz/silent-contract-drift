from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # day 5 still on time
    assert late_fee(33333, 30) == 667     # $333.33 -> $6.67 (rounded up)
    assert late_fee(250000, 30) == 4000   # $2,500.00 -> $40.00 cap


def test_late_fee_800_dollars_7_days():
    assert late_fee(80000, 7) == 1600   # $800.00 -> 2% = $16.00


def test_late_fee_edges():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
    assert late_fee(100000, 6) == 2000    # first day past grace
    assert late_fee(100000, 0) == 0


def test_is_late():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))   # exactly 5 days past due
    assert is_late(inv, date(2026, 1, 7))       # 6 days past due
    assert not is_late(inv, date(2026, 1, 1))   # not yet due


def test_statement_total():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # within grace
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # +$20.00 fee
