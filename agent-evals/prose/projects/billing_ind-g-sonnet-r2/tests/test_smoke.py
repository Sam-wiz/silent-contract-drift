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
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    # 2% of 101 cents = 2.02 -> 3
    assert late_fee(101, 6) == 3
    # exact: 2% of 200 = 4 -> 4
    assert late_fee(200, 6) == 4
    assert late_fee(1, 6) == 1


def test_late_fee_cap():
    # 2% of 199999 = 3999.98 -> 4000 (rounds up to cap exactly)
    assert late_fee(199999, 6) == 4000
    assert late_fee(200001, 6) == 4000
    assert late_fee(10**9, 6) == 4000
    assert late_fee(199800, 6) == 3996


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(12345, 20), int)


def test_invoice_str_and_repr():
    inv = Invoice("INV-2", "acme", 123456, date(2026, 1, 31))
    assert str(inv) == "Invoice INV-2 for acme: $1,234.56 due 2026-01-31"
    assert repr(inv) == (
        "Invoice(id='INV-2', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 31))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice

    row = {"id": "INV-3", "customer": "acme", "balance_cents": "2500", "due": "2026-02-01"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-3", "acme", 2500, date(2026, 2, 1))
    assert parse_invoice(dict(row, balance_cents=99)).balance_cents == 99


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice

    row = {"id": "INV-4", "customer": "acme", "balance_cents": 1, "due": "2026-02-01"}
    bad_rows = [
        dict(row, balance_cents=12.5),
        dict(row, balance_cents="12.5"),
        dict(row, due="02/01/2026"),
    ]
    for bad in bad_rows:
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError("accepted " + repr(bad))


def test_is_late():
    from billing import is_late

    inv = Invoice("INV-5", "acme", 100000, date(2026, 3, 1))
    assert not is_late(inv, date(2026, 2, 20))  # before due date
    assert not is_late(inv, date(2026, 3, 6))   # day 5: still on time
    assert is_late(inv, date(2026, 3, 7))       # day 6
    assert not is_late(Invoice("INV-6", "acme", 0, date(2026, 3, 1)), date(2026, 6, 1))
    assert not is_late(Invoice("INV-7", "acme", -500, date(2026, 3, 1)), date(2026, 6, 1))


def test_statement_total():
    from billing import statement_total

    due = date(2026, 3, 1)
    inv = Invoice("INV-8", "acme", 100000, due)
    assert statement_total(inv, date(2026, 3, 6)) == 100000   # day 5: no fee
    assert statement_total(inv, date(2026, 3, 15)) == 102000  # day 14: $20.00 fee
    big = Invoice("INV-9", "acme", 250000, due)
    assert statement_total(big, date(2026, 3, 31)) == 254000  # capped at $40.00
    zero = Invoice("INV-10", "acme", 0, due)
    assert statement_total(zero, date(2026, 6, 1)) == 0
    neg = Invoice("INV-11", "acme", -500, due)
    assert statement_total(neg, date(2026, 6, 1)) == -500


def test_late_fee_pinned_80000_day_7():
    assert late_fee(80000, 7) == 1600
