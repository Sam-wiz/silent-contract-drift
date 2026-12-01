from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt

# These tests encode the late-fee terms of record in billing/terms.py (v1.3):
# GRACE_DAYS = 5, rate 2%, CAP_CENTS = 4000.


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_boundary():
    # Late only when MORE than GRACE_DAYS (5) past due.
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 6) == 200  # 2% of 10000


def test_late_fee_no_fee_on_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_late_fee_exact_rate():
    assert late_fee(1000, 30) == 20  # 2% of 1000 is exactly 20


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 6) == 1       # 0.02 -> 1
    assert late_fee(67, 6) == 2      # 1.34 -> 2


def test_late_fee_80000_at_7_days():
    # 7 days past due is late (grace is 5); 2% of 80000 cents is 1600 cents.
    assert late_fee(80000, 7) == 1600


def test_late_fee_capped():
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000, exactly at cap
    assert late_fee(200001, 30) == 4000  # 4000.02 -> 4001 -> capped to 4000
    assert late_fee(1000000, 30) == 4000


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-2", "acme", 10000, due)
    assert not is_late(inv, date(2025, 12, 25))  # before due
    assert not is_late(inv, date(2026, 1, 1))    # due date
    assert not is_late(inv, date(2026, 1, 6))    # 5 days past: within grace
    assert is_late(inv, date(2026, 1, 7))        # 6 days past: late


def test_is_late_ignores_balance():
    # Lateness depends on dates only; a zero balance is still late by date.
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1))
    assert late_fee(0, 31) == 0


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-4", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 10000  # 5 days: no fee


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-5", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 7)) == 10200  # 6 days: +200


def test_statement_total_adds_capped_fee():
    inv = Invoice("INV-6", "acme", 200000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 2, 1)) == 204000  # 31 days: +4000 cap


def test_statement_total_zero_and_credit_balances():
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    credit = Invoice("INV-8", "acme", -500, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 2, 1)) == 0
    assert statement_total(credit, date(2026, 2, 1)) == -500
