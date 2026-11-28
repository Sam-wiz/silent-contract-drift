from datetime import date

from billing import Invoice
from billing.fees import late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    row = {"id": "INV-9", "customer": "acme", "balance_cents": "1500", "due": "2026-03-05"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-9", "acme", 1500, date(2026, 3, 5))
    assert parse_invoice({**row, "balance_cents": 1500}).balance_cents == 1500
    assert isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_input():
    row = {"id": "INV-9", "customer": "acme", "balance_cents": 1500, "due": "2026-03-05"}
    for bad in ({**row, "balance_cents": 15.5}, {**row, "balance_cents": "15.5"},
                {**row, "due": "03/05/2026"}):
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"accepted {bad}")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500
    assert late_fee(200000, 30) == 2500


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0
    assert late_fee(100000, 11) == 1500


def test_late_fee_rounds_up():
    assert late_fee(1, 30) == 1  # 0.015 cents -> 1 cent
    assert late_fee(101, 30) == 2  # 1.515 -> 2
    assert late_fee(100, 30) == 2  # 1.5 -> 2


def test_late_fee_cap():
    assert late_fee(166666, 30) == 2500  # 2499.99 -> 2500
    assert late_fee(166667, 30) == 2500
    assert late_fee(10**9, 365) == 2500


def test_late_fee_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late():
    from billing import is_late

    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 11))  # day 10: still on time
    assert is_late(inv, date(2026, 1, 12))  # day 11
    assert not is_late(inv, date(2025, 12, 1))  # before due date
    assert not is_late(Invoice("INV-2", "acme", 0, due), date(2026, 3, 1))
    assert not is_late(Invoice("INV-3", "acme", -500, due), date(2026, 3, 1))
    assert is_late(Invoice("INV-4", "acme", 1, due), date(2026, 3, 1))


def test_statement_total():
    from billing import statement_total

    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 11)) == 100000  # day 10: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 101500  # day 14: $15.00
    big = Invoice("INV-2", "acme", 200000, due)
    assert statement_total(big, date(2026, 1, 31)) == 202500  # capped
    assert statement_total(Invoice("INV-3", "acme", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_80000_day_7():
    # Day 7 is inside the 10-day grace period, so no fee (docs/SPEC.md).
    assert late_fee(80000, 7) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(33333, 30), int)
