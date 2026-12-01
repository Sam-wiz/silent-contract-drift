from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1            # 0.02 cents -> 1 cent
    assert late_fee(33333, 6) == 667      # 666.66 cents -> 667 cents


def test_late_fee_cap_boundary():
    assert late_fee(200000, 6) == 4000    # 4000.00 cents, exactly at cap
    assert late_fee(200001, 6) == 4000    # 4000.02 -> 4001, capped to 4000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_80000_cents_7_days():
    assert late_fee(80000, 7) == 1600     # $800.00, 7 days -> 2% = $16.00


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-2", "acme", 1000, due)
    assert is_late(inv, date(2026, 1, 1)) is False   # due day
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5, still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6, late


def test_is_late_ignores_balance():
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 20)) is True


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 100000, due)              # $1,000.00
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days: + $20.00
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # day 5: no fee
    assert statement_total(inv, date(2025, 12, 20)) == 100000  # before due: no fee

    big = Invoice("INV-5", "acme", 250000, due)              # $2,500.00
    assert statement_total(big, date(2026, 1, 31)) == 254000  # 30 days: + $40.00 cap

    neg = Invoice("INV-6", "acme", -5000, due)               # credit balance
    assert statement_total(neg, date(2026, 1, 31)) == -5000  # no fee on negative
