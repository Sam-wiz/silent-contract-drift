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
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000  # cap


def test_late_fee_grace_period():
    # On day 5 still on time; day 6 is late.
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of 33333 cents = 666.66 -> rounds up to 667.
    assert late_fee(33333, 6) == 667
    # 2% of 1 cent = 0.02 -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1


def test_late_fee_80000_day_7():
    # $800.00 at 2% = $16.00 = 1600 cents; 7 days is past the 5-day grace period; under the cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_cap():
    assert late_fee(200100, 6) == 4000  # 2% just over $40 -> capped
    assert late_fee(10**9, 60) == 4000


def test_statement_total_adds_late_fee():
    # $1,000.00 due 2026-01-01, as of 14 days later: 2% fee = $20.00.
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000
    # Cap: $2,500.00 at 30 days past due -> $40.00 fee.
    big = Invoice("INV-6", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # $2,500.00 + $40.00


def test_statement_total_zero_balance():
    inv = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False  # due date itself
    assert is_late(inv, date(2026, 1, 6)) is False  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True   # day 6: late


def test_is_late_before_due():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 20)) is False


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 20)) == 100000  # before due
    assert statement_total(inv, date(2026, 1, 6)) == 100000    # day 5
