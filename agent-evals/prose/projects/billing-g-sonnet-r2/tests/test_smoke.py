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
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    assert late_fee(1, 30) == 1
    assert late_fee(25, 30) == 1  # 0.50 -> 1
    assert late_fee(51, 30) == 2  # 1.02 -> 2
    assert late_fee(49, 30) == 1  # 0.98 -> 1
    assert late_fee(50, 30) == 1  # exactly 1.00
    assert late_fee(100, 30) == 2  # exactly 2.00


def test_late_fee_cap():
    assert late_fee(199950, 30) == 3999  # exactly 39.99
    assert late_fee(199951, 30) == 4000  # 39.9902 -> 40.00
    assert late_fee(200000, 30) == 4000
    assert late_fee(10**9, 30) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(12345, 30), int)


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def _row(**overrides):
    row = dict(id="INV-2", customer="acme", balance_cents="1500", due="2026-03-04")
    row.update(overrides)
    return row


def test_parse_invoice():
    from billing.utils import parse_invoice

    assert parse_invoice(_row()) == Invoice("INV-2", "acme", 1500, date(2026, 3, 4))
    assert parse_invoice(_row(balance_cents=1500)).balance_cents == 1500
    assert parse_invoice(_row(balance_cents="-250")).balance_cents == -250


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice

    for overrides in (dict(balance_cents="12.50"), dict(balance_cents=12.5),
                      dict(balance_cents=True), dict(due="03/04/2026")):
        try:
            parse_invoice(_row(**overrides))
        except ValueError:
            continue
        raise AssertionError(f"accepted {overrides}")
    row = _row()
    del row["customer"]
    try:
        parse_invoice(row)
    except KeyError:
        return
    raise AssertionError("accepted missing key")


def test_is_late():
    from billing import is_late

    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6
    assert is_late(inv, date(2026, 6, 1))
    # Date-only: agrees with late_fee's grace boundary.
    assert is_late(inv, date(2026, 1, 7)) == (late_fee(1000, 6) > 0)
    assert is_late(inv, date(2026, 1, 6)) == (late_fee(1000, 5) > 0)


def test_statement_total():
    from billing import statement_total

    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 100000, due)
    assert statement_total(inv, date(2025, 12, 1)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: on time
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00
    big = Invoice("INV-5", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000  # cap: +$40.00
    small = Invoice("INV-6", "acme", 33333, due)
    assert statement_total(small, date(2026, 1, 31)) == 34000  # +$6.67


def test_statement_total_no_fee_on_nonpositive_balance():
    from billing import statement_total

    late = date(2026, 6, 1)
    assert statement_total(Invoice("INV-7", "acme", 0, date(2026, 1, 1)), late) == 0
    assert statement_total(Invoice("INV-8", "acme", -5000, date(2026, 1, 1)), late) == -5000


def test_late_fee_800_dollars_7_days():
    assert late_fee(80000, 7) == 1600
