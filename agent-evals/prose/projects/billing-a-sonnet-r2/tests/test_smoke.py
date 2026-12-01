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
    assert late_fee(100000, -5) == 0
    assert late_fee(100000, 11) == 1500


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
    assert late_fee(-1000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(33333, 30), int)


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = dict(id="INV-7", customer="acme", balance_cents="12345", due="2026-03-05")
    inv = parse_invoice(row)
    assert inv == Invoice("INV-7", "acme", 12345, date(2026, 3, 5))
    assert isinstance(inv.balance_cents, int)
    row["balance_cents"] = 500
    assert parse_invoice(row).balance_cents == 500


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    base = dict(id="INV-7", customer="acme", balance_cents=1, due="2026-03-05")
    for key, bad in (("balance_cents", 1.5), ("balance_cents", "12.50"), ("due", "03/05/2026")):
        row = dict(base)
        row[key] = bad
        try:
            parse_invoice(row)
        except ValueError:
            continue
        raise AssertionError("accepted " + repr(bad))
    row = dict(base)
    del row["id"]
    try:
        parse_invoice(row)
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing key")


def test_is_late_grace_boundary():
    from datetime import timedelta
    from billing import is_late
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 1000, due)
    assert not is_late(inv, due - timedelta(days=3))
    assert not is_late(inv, due)
    assert not is_late(inv, due + timedelta(days=10))
    assert is_late(inv, due + timedelta(days=11))
    assert is_late(inv, due + timedelta(days=100))


def test_statement_total():
    from datetime import timedelta
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, due + timedelta(days=10)) == 100000
    assert statement_total(inv, due + timedelta(days=14)) == 101500
    assert statement_total(inv, due + timedelta(days=90)) == 101500
    big = Invoice("INV-2", "acme", 200000, due)
    assert statement_total(big, due + timedelta(days=30)) == 202500
    assert statement_total(Invoice("INV-3", "acme", 33333, due), due + timedelta(days=30)) == 33833
    assert statement_total(Invoice("INV-4", "acme", 0, due), due + timedelta(days=30)) == 0
    credit = Invoice("INV-5", "acme", -500, due)
    assert statement_total(credit, due + timedelta(days=30)) == -500


def test_late_fee_within_grace_period():
    from billing import late_fee
    # $800.00, 7 days past due: within the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0
