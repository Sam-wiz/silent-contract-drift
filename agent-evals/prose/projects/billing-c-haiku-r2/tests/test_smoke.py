from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md, "Late fees" (v1.3).
    assert late_fee(100000, 14) == 2000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0  # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667  # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_zero_and_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 30) == 1
    # 2% of 101 cents is 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, 30) == 3


def test_late_fee_cap():
    assert late_fee(200000, 30) == 4000  # exactly 2% of $2,000.00 = cap
    assert late_fee(200001, 30) == 4000  # just over the cap threshold
    assert late_fee(10**9, 30) == 4000


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False  # due today
    assert is_late(inv, date(2026, 1, 6)) is False  # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7)) is True  # 6 days: late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False


def test_statement_total_within_grace():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # 5 days: no fee


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 7)) == 102000  # 6 days: +$20.00
    big = Invoice("INV-6", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # 30 days: +$40.00 cap


def test_statement_total_no_fee_for_non_positive_balance():
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 1, 31)) == 0
    credit = Invoice("INV-8", "acme", -5000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 1, 31)) == -5000


def test_statement_total_before_due_date():
    inv = Invoice("INV-9", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 31)) == 100000


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due: late (> 5 days), 2% = 1600 cents, under the cap.
    assert late_fee(80000, 7) == 1600
