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
    assert late_fee(100_000, 14) == 2_000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0        # $1,000.00, 5 days -> $0.00
    assert late_fee(33_333, 30) == 667      # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period_boundary():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents, which rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 50 cents is exactly 1 cent.
    assert late_fee(50, 6) == 1
    # 2% of 51 cents is 1.02 cents, which rounds up to 2 cents.
    assert late_fee(51, 6) == 2
    # Exact value: 2% of 200 cents is exactly 4 cents.
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    # $1,999.00 * 2% = $39.98, under the cap.
    assert late_fee(199_900, 6) == 3_998
    # $2,000.00 * 2% = $40.00, exactly the cap.
    assert late_fee(200_000, 6) == 4_000
    # $2,000.01 * 2% = $40.0002, rounds up to $40.01, so the cap applies.
    assert late_fee(200_001, 6) == 4_000
    assert late_fee(1_000_000, 365) == 4_000
    assert late_fee(10_000_000, 6) == 4_000


def test_late_fee_seven_days_past_due():
    # $800.00 at 2% = $16.00 = 1600 cents; 7 days is past the 5-day grace period.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due day
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6: first late day


def test_is_late_before_due_is_not_late():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 10))
    assert is_late(inv, date(2026, 1, 1)) is False


def test_is_late_ignores_balance():
    # Lateness is a date rule; a zero balance is still late by date.
    inv = Invoice("INV-4", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1)) is True


def test_statement_total_on_time_is_balance():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100_000   # day 5: no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # day 14: +$20.00


def test_statement_total_capped_fee():
    inv = Invoice("INV-7", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254_000  # day 30: $2,500.00 + $40.00 cap


def test_statement_total_zero_or_negative_balance_has_no_fee():
    zero = Invoice("INV-8", "acme", 0, date(2026, 1, 1))
    neg = Invoice("INV-9", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 2, 1)) == 0
    assert statement_total(neg, date(2026, 2, 1)) == -5_000
