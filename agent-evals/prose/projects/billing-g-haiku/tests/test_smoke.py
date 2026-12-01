from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_worked_examples():
    # Worked examples from docs/SPEC.md (v1.3), "Late fees".
    assert late_fee(100_000, 14) == 2_000      # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0           # $1,000.00, 5 days -> $0.00
    assert late_fee(33_333, 30) == 667         # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000      # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 333 cents is 6.66 cents -> rounds up to 7 cents.
    assert late_fee(333, 6) == 7
    # 2% of 150 cents is exactly 3 cents -> no rounding.
    assert late_fee(150, 6) == 3


def test_late_fee_cap():
    assert late_fee(200_000, 6) == 4_000       # exactly at the cap
    assert late_fee(200_001, 6) == 4_000       # 2% is 4000.02 cents -> capped
    assert late_fee(10_000_000, 365) == 4_000


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due: 7 > 5 grace days, 2% of 80000 = 1600 exactly.
    assert late_fee(80_000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_boundary():
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due today
    assert is_late(inv, date(2026, 1, 6)) is False   # 5 days past: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # 6 days past: late


def test_is_late_before_due_date():
    inv = Invoice("INV-4", "acme", 1000, date(2026, 1, 10))
    assert is_late(inv, date(2026, 1, 1)) is False


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 100_000      # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100_000      # 5 days: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102_000     # 14 days: +$20.00
    big = Invoice("INV-6", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 2, 1)) == 254_000      # capped at $40.00


def test_statement_total_zero_or_negative_balance():
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 3, 1)) == 0
    credit = Invoice("INV-8", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -5_000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice_string_and_int_balance():
    a = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "123456", "due": "2026-01-01"})
    b = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 123456, "due": "2026-01-01"})
    assert a == b == Invoice("INV-2", "acme", 123456, date(2026, 1, 1))


def test_parse_invoice_rejects_bad_input():
    bad_rows = [
        {"id": "x", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"},
        {"id": "x", "customer": "acme", "balance_cents": 10.0, "due": "2026-01-01"},
        {"id": "x", "customer": "acme", "balance_cents": "10", "due": "01/01/2026"},
    ]
    for row in bad_rows:
        try:
            parse_invoice(row)
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"expected rejection for {row!r}")
