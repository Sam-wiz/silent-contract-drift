from datetime import date

from billing import Invoice
from billing.fees import is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact value 2 cents -> 2 cents.
    assert late_fee(100, 6) == 2
    # Exact whole-cent value (4 cents) is not bumped up.
    assert late_fee(200, 6) == 4
    # 2% of 101 cents is 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, 6) == 3


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_cap_is_exact():
    # 2% of $2,000.00 is exactly $40.00, the cap.
    assert late_fee(200000, 6) == 4000
    # 2% of $2,000.01 is 40.0002 -> rounds up to 40.01, so the cap applies.
    assert late_fee(200001, 6) == 4000
    assert late_fee(10**9, 6) == 4000


def test_late_fee_80000_cents_day_7():
    # $800.00 at 2% is exactly $16.00 (1600 cents); 7 days is past the grace period.
    assert late_fee(80000, 7) == 1600


def test_late_fee_returns_int_cents():
    assert isinstance(late_fee(100000, 14), int)


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due date itself
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6: late


def test_statement_total_on_time_is_balance():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # day 5: no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00
    inv2 = Invoice("INV-6", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv2, date(2026, 1, 31)) == 254000  # day 30: cap $40.00


def test_statement_total_credit_and_zero_have_no_fee():
    assert statement_total(Invoice("INV-7", "acme", 0, date(2026, 1, 1)), date(2026, 2, 1)) == 0
    assert statement_total(Invoice("INV-8", "acme", -500, date(2026, 1, 1)), date(2026, 2, 1)) == -500


def test_is_late_ignores_balance():
    # Lateness is date-only; a zero balance is late by date but incurs no fee.
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 10)) is True
    assert late_fee(inv.balance_cents, 9) == 0
