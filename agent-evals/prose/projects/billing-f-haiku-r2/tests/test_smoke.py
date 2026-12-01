from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md, "Late fees".
    assert late_fee(100000, 14) == 2000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0  # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667  # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250000, 30) == 4000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000  # first day that is late


def test_late_fee_no_fee_for_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_whole_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 30) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 30) == 2


def test_late_fee_cap():
    # 2% of 200001 cents is 4000.02 cents -> rounds to 4001 -> capped at 4000.
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 365) == 4000


def test_statement_total():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 20)) == 100000  # before due: no fee
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: still on time
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: balance + $20.00
    big = Invoice("INV-2", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # fee capped at $40.00


def test_late_fee_literal_amount():
    # $800.00 at 7 days past due: 2% is $16.00 (1600 cents), under the cap.
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_boundary():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False  # before due
    assert is_late(inv, date(2026, 1, 1)) is False  # due date
    assert is_late(inv, date(2026, 1, 6)) is False  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True  # day 6: late
