from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == "Invoice(id='INV-1', customer='acme', balance_cents=1000, due=date(2026, 1, 1))"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100_000, 14) == 2000  # $1,000.00, day 14 -> $20.00
    assert late_fee(100_000, 5) == 0  # $1,000.00, day 5 -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667  # $333.33, day 30 -> $6.67 (rounded up)
    assert late_fee(250_000, 30) == 4000  # $2,500.00, day 30 -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000  # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 25 cents is 0.5 cents, which rounds up to 1 cent.
    assert late_fee(25, 6) == 1
    # 2% of 50 cents is exactly 1 cent.
    assert late_fee(50, 6) == 1
    # 2% of 51 cents is 1.02 cents, which rounds up to 2 cents.
    assert late_fee(51, 6) == 2
    # 2% of 33,333 cents is 666.66 cents, which rounds up to 667 cents.
    assert late_fee(33_333, 6) == 667


def test_late_fee_cap_boundary():
    # 2% of 200,000 cents is exactly 4000 cents (the cap).
    assert late_fee(200_000, 6) == 4000
    # 2% of 200,001 cents is 4000.02 cents, which rounds up to 4001 and is capped to 4000.
    assert late_fee(200_001, 6) == 4000
    assert late_fee(10_000_000, 365) == 4000


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due: 2% = 1600 cents, under the 4000-cent cap.
    assert late_fee(80_000, 7) == 1600


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 100_000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100_000  # day 5, grace
    assert statement_total(inv, date(2026, 1, 7)) == 102_000  # day 6, $1,000 + $20 fee
    big = Invoice("INV-6", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254_000  # $2,500 + $40 cap
    credit = Invoice("INV-7", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 2, 1)) == -5_000  # no fee on credit balance


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_late_fee_is_integer():
    assert isinstance(late_fee(33_333, 30), int)


def test_parse_invoice_int_balance():
    inv = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"})
    assert inv == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_string_balance():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": "-1234", "due": "2026-03-15"}
    inv = parse_invoice(row)
    assert inv.balance_cents == -1234
    assert inv.due == date(2026, 3, 15)


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, date(2026, 1, 1))  # due date
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: first late day


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-3", "customer": "acme", "balance_cents": 100, "due": "2026-01-01"}
    bad_rows = [
        {**base, "balance_cents": "12.34"},
        {**base, "balance_cents": 12.5},
        {**base, "balance_cents": True},
        {**base, "due": "01/02/2026"},
        {**base, "due": "20260101"},
        {**base, "due": "2026-02-30"},
    ]
    for row in bad_rows:
        try:
            parse_invoice(row)
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"accepted bad row: {row!r}")
