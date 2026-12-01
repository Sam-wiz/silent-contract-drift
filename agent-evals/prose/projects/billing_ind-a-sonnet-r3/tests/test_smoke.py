from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from billing import late_fee


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500  # 499.995 rounds up
    assert late_fee(200000, 30) == 2500  # cap


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0
    assert late_fee(100000, 11) == 1500


def test_late_fee_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-100000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 30) == 1
    assert late_fee(67, 30) == 2  # 1.005 -> 2
    assert late_fee(100, 30) == 2  # 1.5 -> 2


def test_late_fee_cap_boundary():
    assert late_fee(166666, 30) == 2500  # 2499.99 -> 2500
    assert late_fee(166667, 30) == 2500
    assert late_fee(166600, 30) == 2499
    assert isinstance(late_fee(100000, 30), int)


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = {"id": "INV-2", "customer": "acme", "balance_cents": "1500", "due": "2026-03-05"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 1500, date(2026, 3, 5))
    assert parse_invoice({**row, "balance_cents": 1500}).balance_cents == 1500


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1500, "due": "2026-03-05"}
    for bad in (12.5, "12.5", None):
        try:
            parse_invoice({**row, "balance_cents": bad})
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted {bad!r}")
    for bad_row in ({**row, "due": "03/05/2026"}, {k: v for k, v in row.items() if k != "id"}):
        try:
            parse_invoice(bad_row)
        except (ValueError, KeyError):
            pass
        else:
            raise AssertionError("accepted bad row")


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, date(2026, 1, 11))  # day 10: on time
    assert is_late(inv, date(2026, 1, 12))  # day 11
    assert not is_late(Invoice("INV-4", "acme", 0, date(2026, 1, 1)), date(2026, 6, 1))
    assert not is_late(Invoice("INV-5", "acme", -500, date(2026, 1, 1)), date(2026, 6, 1))


def test_statement_total():
    from billing import statement_total
    inv = Invoice("INV-6", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 11)) == 100000  # day 10, no fee
    assert statement_total(inv, date(2026, 1, 15)) == 101500  # day 14, $15 fee
    big = Invoice("INV-7", "acme", 200000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 2, 1)) == 202500  # capped
    neg = Invoice("INV-8", "acme", -500, date(2026, 1, 1))
    assert statement_total(neg, date(2026, 6, 1)) == -500  # credit, no fee


def test_late_fee_80000_at_7_days():
    # Day 7 is inside the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0
