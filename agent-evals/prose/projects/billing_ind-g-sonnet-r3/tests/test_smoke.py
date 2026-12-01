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
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    from billing import late_fee
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    from billing import late_fee
    # 2% of 1 cent = 0.02 -> rounds up to 1 cent
    assert late_fee(1, 30) == 1
    # 2% of 67 cents = 1.34 -> 2 cents
    assert late_fee(67, 30) == 2
    # exact: 2% of 200 cents = 4
    assert late_fee(200, 30) == 4


def test_late_fee_cap_boundary():
    from billing import late_fee
    assert late_fee(199900, 30) == 3998
    assert late_fee(199901, 30) == 3999  # 3998.02 rounds up
    assert late_fee(200000, 30) == 4000  # exactly the cap
    assert late_fee(200001, 30) == 4000  # capped
    assert late_fee(10**9, 30) == 4000


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6
    assert not is_late(Invoice("INV-2", "acme", 0, date(2026, 1, 1)), date(2026, 3, 1))
    assert not is_late(Invoice("INV-3", "acme", -500, date(2026, 1, 1)), date(2026, 3, 1))


def test_late_fee_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = dict(id="INV-9", customer="acme", balance_cents="2500", due="2026-03-05")
    assert parse_invoice(row) == Invoice("INV-9", "acme", 2500, date(2026, 3, 5))
    row["balance_cents"] = 2500
    assert parse_invoice(row).balance_cents == 2500


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    base = dict(id="INV-9", customer="acme", balance_cents=1, due="2026-03-05")
    for bad in (dict(balance_cents=12.5), dict(balance_cents="12.5"), dict(due="03/05/2026")):
        try:
            parse_invoice(dict(base, **bad))
        except ValueError:
            continue
        raise AssertionError("accepted " + repr(bad))
    try:
        parse_invoice(dict(id="x"))
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing keys")


def test_statement_total():
    from billing import statement_total
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 31)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: $20 fee
    big = Invoice("INV-2", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # capped at $40
    neg = Invoice("INV-3", "acme", -500, date(2026, 1, 1))
    assert statement_total(neg, date(2026, 3, 1)) == -500  # credit, no fee


def test_late_fee_80000_day_7():
    from billing import late_fee
    assert late_fee(80000, 7) == 1600
