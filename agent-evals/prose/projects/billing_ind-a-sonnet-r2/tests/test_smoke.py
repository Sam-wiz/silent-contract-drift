from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from billing import late_fee


def test_late_fee_examples():
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500
    assert late_fee(200000, 30) == 2500


def test_late_fee_grace_boundary():
    assert late_fee(100000, 11) == 1500
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    assert late_fee(1, 11) == 1      # 0.015 cents -> 1 cent
    assert late_fee(67, 11) == 2     # 1.005 -> 2
    assert late_fee(100, 11) == 2    # 1.5 -> 2


def test_late_fee_cap():
    assert late_fee(166666, 11) == 2500  # 2499.99 -> 2500
    assert late_fee(166667, 11) == 2500
    assert late_fee(10**9, 99) == 2500


def test_late_fee_no_fee_on_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def _row(**overrides):
    row = dict(id="INV-2", customer="acme", balance_cents="1500", due="2026-03-05")
    row.update(overrides)
    return row


def test_parse_invoice():
    from billing.utils import parse_invoice
    inv = parse_invoice(_row())
    assert inv == Invoice("INV-2", "acme", 1500, date(2026, 3, 5))
    assert parse_invoice(_row(balance_cents=1500)).balance_cents == 1500


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    for bad in (
        _row(balance_cents=15.5),
        _row(balance_cents="15.50"),
        _row(due="03/05/2026"),
    ):
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted {bad}")


def test_is_late():
    from billing import is_late
    due = date(2026, 1, 1)
    inv = Invoice("INV-3", "acme", 100000, due)
    assert not is_late(inv, date(2026, 1, 11))   # day 10: on time
    assert is_late(inv, date(2026, 1, 12))       # day 11: late
    assert not is_late(inv, date(2025, 12, 1))   # before due date
    assert not is_late(Invoice("INV-4", "acme", 0, due), date(2026, 6, 1))
    assert not is_late(Invoice("INV-5", "acme", -500, due), date(2026, 6, 1))
    assert is_late(Invoice("INV-6", "acme", 1, due), date(2026, 6, 1))  # 1 cent fee


def test_statement_total():
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 11)) == 100000   # grace period
    assert statement_total(inv, date(2026, 1, 15)) == 101500   # 14 days late
    big = Invoice("INV-8", "acme", 200000, due)
    assert statement_total(big, date(2026, 1, 31)) == 202500   # capped fee
    assert statement_total(Invoice("INV-9", "acme", -500, due), date(2026, 6, 1)) == -500


def test_late_fee_within_grace_period():
    # $800.00, 7 days past due: inside the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0
