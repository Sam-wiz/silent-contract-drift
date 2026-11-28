from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice():
    from billing.utils import parse_invoice

    row = {"id": "INV-9", "customer": "acme", "balance_cents": "123456",
           "due": "2026-03-05"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-9", "acme", 123456, date(2026, 3, 5))
    assert parse_invoice({**row, "balance_cents": 50}).balance_cents == 50


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice

    row = {"id": "INV-9", "customer": "acme", "balance_cents": 1,
           "due": "2026-03-05"}
    for bad in ({"balance_cents": 10.5}, {"balance_cents": "10.5"},
                {"due": "03/05/2026"}):
        try:
            parse_invoice({**row, **bad})
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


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
    assert late_fee(1, 30) == 1  # 0.02 cents -> 1 cent
    assert late_fee(51, 30) == 2  # 1.02 -> 2
    assert late_fee(1000, 30) == 20  # exact, no extra cent


def test_late_fee_cap():
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000
    assert late_fee(200000, 30) == 4000  # exactly the cap
    assert late_fee(200001, 30) == 4000  # 4000.02 -> capped
    assert late_fee(10**9, 30) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(33333, 30), int)


def test_is_late():
    from billing import is_late

    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due
    assert not is_late(inv, date(2026, 1, 6))  # day 5: on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert not is_late(Invoice("INV-2", "acme", 0, date(2026, 1, 1)),
                       date(2026, 3, 1))  # zero balance never late


def test_statement_total():
    from billing import statement_total

    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 25)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: $20 fee
    big = Invoice("INV-2", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # capped at $40
    neg = Invoice("INV-3", "acme", -500, date(2026, 1, 1))
    assert statement_total(neg, date(2026, 3, 1)) == -500  # credit, no fee


def test_late_fee_800_dollars_day_7():
    assert late_fee(80000, 7) == 1600
