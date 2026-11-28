from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Late fees, per docs/SPEC.md v1.3 "Late fees". Money in integer cents.

def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> on time
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0       # day 5 is still on time
    assert late_fee(100000, 6) == 2000    # first late day


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1            # 0.02 cents -> 1 cent
    assert late_fee(51, 6) == 2           # 1.02 cents -> 2 cents
    assert late_fee(50, 6) == 1           # exactly 1.00 cent -> 1 cent


def test_late_fee_cap():
    assert late_fee(199000, 6) == 3980    # just under cap, not capped
    assert late_fee(200000, 6) == 4000    # exactly at cap
    assert late_fee(200001, 6) == 4000    # 40.0002 -> rounds up, capped
    assert late_fee(10**9, 365) == 4000   # far over cap


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-2", "acme", 100000, due)
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, due)                 # on due date
    assert not is_late(inv, date(2026, 1, 6))    # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))        # day 6: late


def test_is_late_ignores_balance():
    # Lateness is date-based; the balance only affects the fee.
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 7))


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_80000_cents_day_7():
    # $800.00, 7 days past due: 2% = $16.00 = 1600 cents, under the cap.
    assert late_fee(80000, 7) == 1600


def test_statement_total_not_late_is_balance():
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 100000, due)
    assert statement_total(inv, date(2025, 12, 31)) == 100000  # before due
    assert statement_total(inv, date(2026, 1, 6)) == 100000    # day 5: no fee


def test_statement_total_late_adds_fee():
    due = date(2026, 1, 1)
    inv = Invoice("INV-5", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 15)) == 102000   # day 14: +$20.00
    big = Invoice("INV-6", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000   # day 30: +$40.00 cap


def test_statement_total_zero_or_negative_balance():
    due = date(2026, 1, 1)
    assert statement_total(Invoice("INV-7", "acme", 0, due), date(2026, 2, 1)) == 0
    assert statement_total(Invoice("INV-8", "acme", -5000, due), date(2026, 2, 1)) == -5000
