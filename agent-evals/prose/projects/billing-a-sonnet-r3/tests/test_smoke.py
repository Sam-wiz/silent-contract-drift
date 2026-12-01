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
    assert late_fee(100000, 10) == 0
    assert late_fee(100000, 11) == 1500
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    from billing import late_fee
    assert late_fee(1, 30) == 1  # 0.015c -> 1c
    assert late_fee(67, 30) == 2  # 1.005c -> 2c
    assert late_fee(100, 30) == 2  # 1.5c -> 2c


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(166666, 30) == 2500  # 2499.99 -> 2500
    assert late_fee(166667, 30) == 2500  # 2500.005 -> capped
    assert late_fee(10**9, 30) == 2500


def test_late_fee_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(33333, 30), int)


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def _row(balance, due="2026-03-05"):
    return dict(id="INV-2", customer="acme", balance_cents=balance, due=due)


def test_parse_invoice():
    from billing.utils import parse_invoice
    assert parse_invoice(_row("2500")) == Invoice("INV-2", "acme", 2500, date(2026, 3, 5))
    inv = parse_invoice(_row(99))
    assert inv.balance_cents == 99 and isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    for bad in (12.5, "12.5", None):
        try:
            parse_invoice(_row(bad))
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted {bad!r}")
    try:
        parse_invoice(_row(1, due="03/05/2026"))
    except ValueError:
        pass
    else:
        raise AssertionError("accepted bad date")


def test_is_late():
    from datetime import timedelta
    from billing import is_late
    inv = Invoice("INV-9", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, inv.due)
    assert not is_late(inv, inv.due + timedelta(days=10))  # day 10 on time
    assert is_late(inv, inv.due + timedelta(days=11))


def test_statement_total():
    from datetime import timedelta
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-10", "acme", 100000, due)
    assert statement_total(inv, due + timedelta(days=14)) == 101500
    assert statement_total(inv, due + timedelta(days=10)) == 100000
    assert statement_total(inv, due - timedelta(days=5)) == 100000
    big = Invoice("INV-11", "acme", 200000, due)
    assert statement_total(big, due + timedelta(days=30)) == 202500  # cap
    paid = Invoice("INV-12", "acme", 0, due)
    assert statement_total(paid, due + timedelta(days=30)) == 0
    credit = Invoice("INV-13", "acme", -500, due)
    assert statement_total(credit, due + timedelta(days=30)) == -500


def test_late_fee_within_grace_period_is_zero():
    from billing import late_fee
    # $800.00 at 7 days past due is inside the 10-day grace period: no fee.
    assert late_fee(80000, 7) == 0
