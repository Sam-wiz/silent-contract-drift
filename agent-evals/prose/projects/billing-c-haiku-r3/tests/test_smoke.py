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
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 75 cents is 1.5 cents -> rounds up to 2 cents.
    assert late_fee(75, 6) == 2
    # Exact result is not bumped up: 2% of 50 cents is 1 cent.
    assert late_fee(50, 6) == 1


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000  # 2% = 4000 exactly, at the cap
    assert late_fee(200001, 6) == 4000  # 2% = 4000.02 -> 4001 -> capped
    assert late_fee(10**9, 60) == 4000


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert is_late(inv, date(2025, 12, 31)) is False  # before due
    assert is_late(inv, due) is False
    assert is_late(inv, date(2026, 1, 6)) is False    # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7)) is True     # 6 days: late


def test_is_late_ignores_balance():
    # Date-only rule: zero balance past the grace period is still late (see fees.is_late).
    inv = Invoice("INV-2", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 31)) is True


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-3", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00
    big = Invoice("INV-4", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000  # day 30: fee capped at $40.00
    credit = Invoice("INV-5", "acme", -5000, due)
    assert statement_total(credit, date(2026, 2, 28)) == -5000  # credit: no fee


def test_late_fee_80000_day_7():
    # $800.00 is 7 days past due: 2% = 1600 cents exactly, under the $40.00 cap.
    assert late_fee(80000, 7) == 1600
