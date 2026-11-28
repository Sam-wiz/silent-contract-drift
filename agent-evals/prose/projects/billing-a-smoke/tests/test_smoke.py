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
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# Late fees, per docs/SPEC.md "Late fees".

def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 1500  # $1,000.00, 14 days -> $15.00
    assert late_fee(100000, 10) == 0  # day 10 is still on time
    assert late_fee(33333, 30) == 500  # $333.33 -> 1.5% = 499.995c, rounded up -> $5.00
    assert late_fee(200000, 30) == 2500  # $2,000.00 -> $30.00, capped at $25.00


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 9) == 0
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500  # first day that is more than 10 days late


def test_late_fee_80000_7_days_is_zero():
    assert late_fee(80000, 7) == 0  # $800.00, 7 days past due is within the 10-day grace period


def test_late_fee_zero_and_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 30) == 1  # 0.015c rounds up to 1c
    assert late_fee(100, 30) == 2  # 1.5c rounds up to 2c
    assert late_fee(66, 30) == 1  # 0.99c rounds up to 1c


def test_late_fee_cap_boundary():
    assert late_fee(166666, 30) == 2500  # 1.5% = 2499.99c -> 2500c, exactly at cap
    assert late_fee(166667, 30) == 2500  # 1.5% = 2500.005c -> 2501c, capped to 2500c
    assert late_fee(10**9, 30) == 2500  # very large balance still capped


# is_late: more than 10 whole days past due.

def test_is_late_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 1000, due)
    assert is_late(inv, date(2025, 12, 31)) is False  # before due
    assert is_late(inv, due) is False  # on due date
    assert is_late(inv, date(2026, 1, 10)) is False  # day 9
    assert is_late(inv, date(2026, 1, 11)) is False  # day 10 is still on time
    assert is_late(inv, date(2026, 1, 12)) is True  # day 11 is late


def test_is_late_ignores_balance():
    due = date(2026, 1, 1)
    as_of = date(2026, 2, 1)  # 31 days past due
    assert is_late(Invoice("INV-5", "acme", 0, due), as_of) is True
    assert is_late(Invoice("INV-6", "acme", -100, due), as_of) is True


# statement_total: balance plus late fee as of a date.

def test_statement_total_on_time_is_balance():
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 11)) == 100000  # day 10, no fee


def test_statement_total_late_adds_fee():
    due = date(2026, 1, 1)
    inv = Invoice("INV-8", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 15)) == 100000 + 1500  # day 14 -> $15.00 fee


def test_statement_total_caps_fee():
    due = date(2026, 1, 1)
    inv = Invoice("INV-9", "acme", 200000, due)
    assert statement_total(inv, date(2026, 1, 31)) == 200000 + 2500  # day 30, capped


def test_statement_total_nonpositive_balance_has_no_fee():
    due = date(2026, 1, 1)
    as_of = date(2026, 2, 1)
    assert statement_total(Invoice("INV-10", "acme", 0, due), as_of) == 0
    assert statement_total(Invoice("INV-11", "acme", -500, due), as_of) == -500


# parse_invoice: build an Invoice from a dict row.

def test_parse_invoice_int_balance():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-15"})
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 1, 15))


def test_parse_invoice_string_balance():
    inv = parse_invoice({"id": "INV-3", "customer": "acme", "balance_cents": "123456", "due": "2026-02-01"})
    assert inv.balance_cents == 123456 and isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_balance():
    for bad in ["10.5", "abc", "", 10.5, None, True]:
        try:
            parse_invoice({"id": "x", "customer": "y", "balance_cents": bad, "due": "2026-01-01"})
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for balance_cents={bad!r}")


def test_parse_invoice_rejects_bad_due():
    for bad in ["2026-02-30", "20260101", "01/15/2026", "2026-1-5", 20260101, None]:
        try:
            parse_invoice({"id": "x", "customer": "y", "balance_cents": 1, "due": bad})
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for due={bad!r}")
