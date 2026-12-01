from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Worked examples from docs/SPEC.md, "Late fees" (v1.3).
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0        # $1,000.00, 5 days -> grace, $0.00
    assert late_fee(33_333, 30) == 667      # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250_000, 30) == 4_000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000
    assert late_fee(100_000, 0) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact value: 2% of 6,667 cents is 133.34 -> 134 cents.
    assert late_fee(6_667, 6) == 134
    # Exact value: 2% of 5,000 cents is 100 -> 100 cents (no spurious round-up).
    assert late_fee(5_000, 6) == 100


def test_late_fee_cap():
    assert late_fee(200_000, 6) == 4_000    # uncapped fee would be 4,000 cents -> exactly the cap
    assert late_fee(200_001, 6) == 4_000    # uncapped fee would be 4,001 cents -> capped
    assert late_fee(10_000_000, 90) == 4_000


def test_late_fee_80000_seven_days():
    # $800.00, 7 days past due (late). 2% of 80,000 cents = 1,600 cents, under the cap.
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-2", "acme", 100_000, due)
    assert not is_late(inv, date(2026, 1, 1))    # 0 days
    assert not is_late(inv, date(2026, 1, 6))    # 5 days -> still on time
    assert is_late(inv, date(2026, 1, 7))        # 6 days -> late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 10))
    assert not is_late(inv, date(2026, 1, 1))


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100_000   # 5 days -> no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # 14 days -> +$20.00


def test_statement_total_capped_fee():
    inv = Invoice("INV-6", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254_000  # $2,500.00 + $40.00 cap = $2,540.00


def test_statement_total_zero_or_negative_balance():
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    neg = Invoice("INV-8", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 3, 1)) == 0
    assert statement_total(neg, date(2026, 3, 1)) == -5_000
