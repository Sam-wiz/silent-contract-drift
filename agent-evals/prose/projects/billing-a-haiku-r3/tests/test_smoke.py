from datetime import date

from billing import Invoice
from billing import is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice_int_and_string_balance():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-15"})
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 1, 15))
    inv = parse_invoice({"id": "INV-3", "customer": "acme", "balance_cents": "-250", "due": "2026-02-01"})
    assert inv == Invoice("INV-3", "acme", -250, date(2026, 2, 1))


def test_parse_invoice_rejects_bad_input():
    bad_rows = [
        {"id": "x", "customer": "a", "balance_cents": "10.00", "due": "2026-01-01"},
        {"id": "x", "customer": "a", "balance_cents": 10.0, "due": "2026-01-01"},
        {"id": "x", "customer": "a", "balance_cents": 10, "due": "01/02/2026"},
    ]
    for row in bad_rows:
        try:
            parse_invoice(row)
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"accepted bad row: {row!r}")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md, "Late fees".
    assert late_fee(100000, 14) == 1500   # $1,000.00, 14 days -> $15.00
    assert late_fee(100000, 10) == 0      # $1,000.00, 10 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 500     # $333.33, 30 days -> $5.00
    assert late_fee(200000, 30) == 2500   # $2,000.00, 30 days -> $25.00 (cap)


def test_late_fee_within_grace_is_zero():
    # $800.00 at 7 days past due: still within the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500   # first late day


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, date(2026, 1, 1))    # due date
    assert not is_late(inv, date(2026, 1, 11))   # day 10: still on time
    assert is_late(inv, date(2026, 1, 12))       # day 11: late


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 11)) == 100000  # day 10: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 101500  # day 14: +$15.00
    big = Invoice("INV-6", "acme", 200000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 2, 1)) == 202500   # day 31: fee capped at $25.00
    credit = Invoice("INV-7", "acme", -5000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -5000  # credit: no fee


def test_late_fee_rounds_up_to_cent():
    # 1.5% of $0.01 = 0.00015 -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of $0.67 = 1.005 cents -> rounds up to 2 cents.
    assert late_fee(67, 11) == 2
    # 1.5% of $6.66 = 9.99 cents -> rounds up to 10 cents.
    assert late_fee(666, 11) == 10


def test_late_fee_cap():
    assert late_fee(166667, 11) == 2500   # just above the cap threshold
    assert late_fee(166666, 11) == 2500   # 1.5% = 2499.99 -> 2500
    assert late_fee(10**9, 365) == 2500


def test_late_fee_no_fee_for_zero_or_negative_balance():
    assert late_fee(0, 60) == 0
    assert late_fee(-5000, 60) == 0
