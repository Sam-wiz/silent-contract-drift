from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0  # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667  # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_whole_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 101 cents is 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, 6) == 3
    # Exact result is not bumped: 2% of 10000 cents is exactly 200 cents.
    assert late_fee(10000, 6) == 200


def test_late_fee_800_dollars_7_days():
    # $800.00, 7 days past due (late): 2% = $16.00 exactly, under the cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_cap():
    assert late_fee(200001, 6) == 4000  # 2% is just over $40.00 -> capped
    assert late_fee(10**9, 365) == 4000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-2", "acme", 100000, due)
    assert not is_late(inv, date(2026, 1, 1))  # 0 days
    assert not is_late(inv, date(2026, 1, 6))  # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7))  # 6 days: late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 10))
    assert not is_late(inv, date(2026, 1, 1))


def test_statement_total():
    due = date(2026, 1, 1)
    # On time: total is just the balance.
    assert statement_total(Invoice("INV-6", "acme", 100000, due), date(2026, 1, 6)) == 100000
    # 14 days past due: $1,000.00 + $20.00 fee.
    assert statement_total(Invoice("INV-7", "acme", 100000, due), date(2026, 1, 15)) == 102000
    # Cap: $2,500.00 + $40.00 fee.
    assert statement_total(Invoice("INV-8", "acme", 250000, due), date(2026, 1, 31)) == 254000
    # Zero and negative balances get no fee.
    assert statement_total(Invoice("INV-9", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("INV-10", "acme", -500, due), date(2026, 3, 1)) == -500


def test_is_late_ignores_balance():
    due = date(2026, 1, 1)
    as_of = date(2026, 2, 1)
    assert is_late(Invoice("INV-4", "acme", 0, due), as_of)
    assert is_late(Invoice("INV-5", "acme", 100000, due), as_of)
