from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Worked examples from docs/SPEC.md v1.3, "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000  # first day that is late


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1       # 0.02 cents -> 1 cent
    assert late_fee(67, 6) == 2      # 1.34 cents -> 2 cents
    assert late_fee(50, 6) == 1      # 1.0 cent exactly -> 1 cent


def test_late_fee_cap():
    assert late_fee(200_000, 6) == 4_000   # 2% is exactly $40.00
    assert late_fee(200_100, 6) == 4_000   # just over: capped
    assert late_fee(10_000_000, 365) == 4_000


def test_late_fee_returns_int():
    assert isinstance(late_fee(33_333, 30), int)


def test_late_fee_80000_at_7_days():
    assert late_fee(80000, 7) == 1600  # $800.00, 7 days late -> $16.00 (2%, under cap)


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))   # due today
    assert not is_late(inv, date(2026, 1, 6))   # 5 days past due: on time
    assert is_late(inv, date(2026, 1, 7))       # 6 days past due: late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 10))
    assert not is_late(inv, date(2026, 1, 1))


def test_is_late_ignores_balance():
    inv = Invoice("INV-4", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1))


def test_statement_total_on_time_is_balance():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100_000  # 5 days: no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # 14 days: +$20.00


def test_statement_total_capped_fee():
    inv = Invoice("INV-7", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254_000  # 30 days: 2% is $50, capped at +$40.00


def test_statement_total_zero_and_credit_balance():
    zero = Invoice("INV-8", "acme", 0, date(2026, 1, 1))
    credit = Invoice("INV-9", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 2, 1)) == 0
    assert statement_total(credit, date(2026, 2, 1)) == -5_000
