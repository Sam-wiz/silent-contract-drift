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
    assert late_fee(1, 30) == 1  # 0.02 cents -> 1 cent
    assert late_fee(67, 30) == 2  # 1.34 -> 2
    assert late_fee(100, 30) == 2  # exactly 2.00 -> 2
    assert late_fee(101, 30) == 3  # 2.02 -> 3


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(199950, 30) == 3999  # exactly 3999.00
    assert late_fee(200000, 30) == 4000  # exactly the cap
    assert late_fee(200001, 30) == 4000  # 4000.02 -> capped
    assert late_fee(10**9, 30) == 4000


def test_late_fee_no_fee_on_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(12345, 30), int)


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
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
    assert parse_invoice(_row()) == Invoice("INV-2", "acme", 1500, date(2026, 3, 5))
    assert parse_invoice(_row(balance_cents=7)).balance_cents == 7


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    for bad in (dict(balance_cents=1.5), dict(balance_cents="12.50"), dict(due="03/05/2026")):
        try:
            parse_invoice(_row(**bad))
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")
    try:
        parse_invoice(dict(id="a"))
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing keys")


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, date(2026, 1, 1))  # due day
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert is_late(inv, date(2026, 3, 1))


def test_is_late_agrees_with_late_fee():
    from billing import is_late, late_fee
    from billing.utils import days_between
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    for day in range(1, 30):
        as_of = date(2026, 1, day)
        assert is_late(inv, as_of) == (late_fee(inv.balance_cents, days_between(inv.due, as_of)) > 0)


def test_statement_total():
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-5", "acme", 100000, due)
    assert statement_total(inv, date(2025, 12, 25)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: on time
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00
    big = Invoice("INV-6", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000  # capped fee
    assert statement_total(Invoice("INV-7", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("INV-8", "acme", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_800_dollars_7_days():
    from billing import late_fee
    # 7 days > 5-day grace; 2% of $800.00 = $16.00, under the $40.00 cap
    assert late_fee(80000, 7) == 1600
