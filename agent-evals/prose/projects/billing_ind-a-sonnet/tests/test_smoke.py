from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    # 2% of 101 cents = 2.02 -> 3
    assert late_fee(101, 6) == 3
    # 2% of 1 cent = 0.02 -> 1
    assert late_fee(1, 6) == 1
    # exact: 2% of 200 cents = 4
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    # 2% of 199999 = 3999.98 -> 4000 (at cap)
    assert late_fee(199999, 30) == 4000
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 30) == 4000
    # just under the cap: 2% of 199900 = 3998
    assert late_fee(199900, 30) == 3998


def test_is_late():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due date
    assert not is_late(inv, date(2026, 1, 6))  # day 5: on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert not is_late(Invoice("INV-3", "acme", 0, date(2026, 1, 1)), date(2026, 3, 1))
    assert not is_late(Invoice("INV-4", "acme", -500, date(2026, 1, 1)), date(2026, 3, 1))


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_parse_invoice():
    row = {"id": "INV-9", "customer": "acme", "balance_cents": "12345", "due": "2026-03-04"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-9", "acme", 12345, date(2026, 3, 4))
    row["balance_cents"] = 500
    assert parse_invoice(row).balance_cents == 500


def test_parse_invoice_rejects_float():
    row = {"id": "INV-9", "customer": "acme", "balance_cents": 1.5, "due": "2026-03-04"}
    try:
        parse_invoice(row)
    except TypeError:
        return
    raise AssertionError("expected TypeError")


def test_late_fee_returns_int():
    assert isinstance(late_fee(12345, 30), int)


def test_statement_total():
    due = date(2026, 1, 1)
    assert statement_total(Invoice("A", "acme", 100000, due), date(2026, 1, 15)) == 102000
    assert statement_total(Invoice("B", "acme", 100000, due), date(2026, 1, 6)) == 100000
    assert statement_total(Invoice("C", "acme", 33333, due), date(2026, 1, 31)) == 34000
    assert statement_total(Invoice("D", "acme", 250000, due), date(2026, 1, 31)) == 254000
    assert statement_total(Invoice("E", "acme", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_80000_at_7_days():
    # $800.00, 7 days past due: late (> 5 days), 2% = $16.00, under the cap.
    assert late_fee(80000, 7) == 1600
