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
    assert late_fee(100000, 14) == 2000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0  # day 5 is still on time
    assert late_fee(33333, 30) == 667  # $333.33 -> $6.6666 rounds up to $6.67
    assert late_fee(250000, 30) == 4000  # $2,500.00 -> $50.00 capped at $40.00


def test_late_fee_grace_boundary():
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent
    assert late_fee(1, 6) == 1
    # 2% of 50 cents is exactly 1 cent
    assert late_fee(50, 6) == 1
    # 2% of 51 cents is 1.02 cents -> rounds up to 2 cents
    assert late_fee(51, 6) == 2


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000  # exactly $40.00
    assert late_fee(200001, 6) == 4000  # just over the cap point, capped
    assert late_fee(10**9, 365) == 4000


def test_late_fee_no_fee_for_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))  # due date
    assert not is_late(inv, date(2026, 1, 6))  # 5 days past due, still on time
    assert is_late(inv, date(2026, 1, 7))  # 6 days past due, late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))


def test_statement_total_on_time_is_balance():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5, no fee


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days -> $20.00 fee


def test_statement_total_applies_cap():
    inv = Invoice("INV-6", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254000  # $2,500.00 + $40.00 capped fee


def test_statement_total_zero_or_negative_balance_has_no_fee():
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    credit = Invoice("INV-8", "acme", -5000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 1, 31)) == 0
    assert statement_total(credit, date(2026, 1, 31)) == -5000


def test_late_fee_exact_value_80000_cents_7_days():
    assert late_fee(80000, 7) == 1600  # $800.00, 7 days -> 2% = $16.00
