from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from billing import is_late, late_fee


def test_late_fee_worked_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # day 5 is still on time
    assert late_fee(33333, 30) == 667     # $333.33 -> $6.6666 rounds up to $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00 -> capped at $40.00


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000    # first day that is late


def test_late_fee_zero_and_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1            # 0.02 cents -> 1 cent
    assert late_fee(50, 6) == 1           # exactly 1 cent
    assert late_fee(51, 6) == 2           # 1.02 cents -> 2 cents


def test_late_fee_cap_boundary():
    assert late_fee(199950, 30) == 3999   # 3999.00 cents, below cap
    assert late_fee(200000, 30) == 4000   # exactly the cap
    assert late_fee(200001, 30) == 4000   # 4000.02 cents -> capped


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))    # due today
    assert not is_late(inv, date(2026, 1, 6))    # 5 days past due: still on time
    assert is_late(inv, date(2026, 1, 7))        # 6 days past due: late


def test_is_late_before_due_date():
    inv = Invoice("INV-5", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))


from billing import statement_total


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-6", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # 5 days: on time, no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days: +$20.00 fee
    assert statement_total(inv, date(2026, 1, 31)) == 102000  # 30 days: fee unchanged in value


def test_statement_total_zero_and_negative_balance():
    inv = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0
    credit = Invoice("INV-8", "acme", -5000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -5000


def test_late_fee_80000_at_7_days():
    assert late_fee(80000, 7) == 1600     # $800.00, 7 days late -> 2% = $16.00


from billing.utils import parse_invoice


def test_parse_invoice_int_and_string_cents():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    assert parse_invoice(row) == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    row["balance_cents"] = "1000"
    assert parse_invoice(row) == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_rejects_decimal_cents():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("decimal balance_cents should be rejected")
