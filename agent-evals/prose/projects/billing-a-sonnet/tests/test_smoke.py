from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    from billing import late_fee
    assert late_fee(100000, 14) == 1500
    assert late_fee(100000, 10) == 0
    assert late_fee(33333, 30) == 500
    assert late_fee(200000, 30) == 2500


def test_late_fee_grace_boundary():
    from billing import late_fee
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0
    assert late_fee(100000, 11) == 1500


def test_late_fee_rounds_up():
    from billing import late_fee
    assert late_fee(1, 30) == 1  # 0.015 cents -> 1 cent
    assert late_fee(67, 30) == 2  # 1.005 cents -> 2
    assert late_fee(100, 30) == 2  # 1.5 cents -> 2
    assert late_fee(200, 30) == 3  # exact 3.0 stays 3


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(166666, 30) == 2500  # 2499.99 -> 2500
    assert late_fee(166667, 30) == 2500
    assert late_fee(10**9, 30) == 2500
    assert late_fee(166600, 30) == 2499


def test_late_fee_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(12345, 30), int)


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice_string_balance():
    from billing.utils import parse_invoice
    inv = parse_invoice({"id": "INV-9", "customer": "acme",
                         "balance_cents": "12345", "due": "2026-03-15"})
    assert inv == Invoice("INV-9", "acme", 12345, date(2026, 3, 15))


def test_parse_invoice_int_balance():
    from billing.utils import parse_invoice
    inv = parse_invoice({"id": "INV-9", "customer": "acme",
                         "balance_cents": 500, "due": "2026-03-15"})
    assert inv.balance_cents == 500 and isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    base = {"id": "I", "customer": "c", "balance_cents": 1, "due": "2026-03-15"}
    for bad in ({"balance_cents": 12.5}, {"balance_cents": "12.5"},
                {"due": "15/03/2026"}):
        try:
            parse_invoice({**base, **bad})
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted {bad}")
    try:
        parse_invoice({"id": "I"})
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing keys")


def test_is_late_boundary():
    from datetime import timedelta
    from billing import is_late
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, inv.due)
    assert not is_late(inv, inv.due + timedelta(days=10))  # day 10 on time
    assert is_late(inv, inv.due + timedelta(days=11))
    assert is_late(inv, inv.due + timedelta(days=60))


def test_statement_total():
    from datetime import timedelta
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, due + timedelta(days=14)) == 101500
    assert statement_total(inv, due + timedelta(days=10)) == 100000
    assert statement_total(inv, due - timedelta(days=5)) == 100000
    big = Invoice("INV-2", "acme", 200000, due)
    assert statement_total(big, due + timedelta(days=30)) == 202500
    assert statement_total(Invoice("INV-3", "acme", 0, due), due + timedelta(days=30)) == 0
    assert statement_total(Invoice("INV-4", "acme", -500, due), due + timedelta(days=30)) == -500


def test_late_fee_800_dollars_7_days():
    from billing import late_fee
    # 7 days past due is within the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0
