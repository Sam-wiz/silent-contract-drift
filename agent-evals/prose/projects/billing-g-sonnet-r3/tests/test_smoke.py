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


def test_late_fee_edges():
    from billing import late_fee
    assert late_fee(100000, 6) == 2000  # first late day
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
    assert late_fee(1, 30) == 1  # rounds up to a cent
    assert late_fee(51, 30) == 2  # 1.02 -> 2
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000
    assert late_fee(200001, 30) == 4000  # capped
    assert isinstance(late_fee(33333, 30), int)


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5: on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late


def test_invoice_str_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = dict(id="INV-2", customer="acme", balance_cents="2500", due="2026-03-04")
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 2500, date(2026, 3, 4))
    assert isinstance(inv.balance_cents, int)
    row["balance_cents"] = 99
    assert parse_invoice(row).balance_cents == 99


def test_statement_total():
    from billing import statement_total
    due = date(2026, 1, 1)
    assert statement_total(Invoice("A", "x", 100000, due), date(2026, 1, 15)) == 102000
    assert statement_total(Invoice("A", "x", 100000, due), date(2026, 1, 6)) == 100000  # day 5
    assert statement_total(Invoice("A", "x", 33333, due), date(2026, 1, 31)) == 34000
    assert statement_total(Invoice("A", "x", 250000, due), date(2026, 1, 31)) == 254000  # cap
    assert statement_total(Invoice("A", "x", -500, due), date(2026, 1, 31)) == -500
    assert statement_total(Invoice("A", "x", 100000, due), date(2025, 12, 1)) == 100000  # not yet due


def test_late_fee_800_dollars_7_days():
    from billing import late_fee
    assert late_fee(80000, 7) == 1600
