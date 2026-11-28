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
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    from billing import late_fee
    assert late_fee(1, 30) == 1        # 0.02 cents -> 1
    assert late_fee(51, 30) == 2       # 1.02 -> 2
    assert late_fee(50, 30) == 1       # 1.00 -> 1
    assert late_fee(33333, 30) == 667  # 666.66 -> 667


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000
    assert late_fee(200001, 30) == 4000  # 4000.02 -> capped
    assert late_fee(10**9, 30) == 4000


def test_late_fee_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(12345, 30), int)


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))   # day 5: on time
    assert is_late(inv, date(2026, 1, 7))       # day 6: late


def test_statement_total():
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 6)) == 100000          # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000         # day 14: $20 fee
    assert statement_total(inv, date(2025, 12, 1)) == 100000         # not yet due
    big = Invoice("INV-2", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000         # cap
    assert statement_total(Invoice("INV-3", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("INV-4", "acme", -500, due), date(2026, 3, 1)) == -500


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = {"id": "INV-9", "customer": "acme", "balance_cents": "12345", "due": "2026-03-04"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-9", "acme", 12345, date(2026, 3, 4))
    assert parse_invoice({**row, "balance_cents": 500}).balance_cents == 500
    assert parse_invoice({**row, "balance_cents": "-500"}).balance_cents == -500


def test_parse_invoice_rejects_floats_and_bad_input():
    from billing.utils import parse_invoice
    row = {"id": "INV-9", "customer": "acme", "balance_cents": 1, "due": "2026-03-04"}
    for bad in ({**row, "balance_cents": 12.5}, {**row, "balance_cents": "12.5"},
                {**row, "due": "03/04/2026"}):
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted {bad}")


def test_late_fee_80000_at_7_days():
    from billing import late_fee
    assert late_fee(80000, 7) == 1600
