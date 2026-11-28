from datetime import date

from billing import Invoice
from billing import is_late, late_fee, statement_total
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
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    assert late_fee(1, 30) == 1
    assert late_fee(51, 30) == 2  # 1.02 cents -> 2
    assert late_fee(50, 30) == 1  # exactly 1 cent


def test_late_fee_cap():
    assert late_fee(200000, 30) == 4000  # exactly at cap
    assert late_fee(200001, 30) == 4000  # 4000.02 -> capped
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000
    assert late_fee(10**9, 30) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(33333, 30), int)


def test_is_late():
    inv = Invoice("INV-9", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5: on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert is_late(inv, date(2026, 3, 1))


def test_parse_invoice():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "1500", "due": "2026-03-05"})
    assert inv == Invoice("INV-2", "acme", 1500, date(2026, 3, 5))
    inv = parse_invoice({"id": "INV-3", "customer": "x", "balance_cents": 99, "due": "2026-03-05"})
    assert inv.balance_cents == 99 and isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_floats():
    for bad in (12.5, "12.5", True):
        try:
            parse_invoice({"id": "a", "customer": "b", "balance_cents": bad, "due": "2026-03-05"})
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_statement_total():
    due = date(2026, 1, 1)
    assert statement_total(Invoice("a", "x", 100000, due), date(2026, 1, 15)) == 102000  # day 14
    assert statement_total(Invoice("a", "x", 100000, due), date(2026, 1, 6)) == 100000  # day 5
    assert statement_total(Invoice("a", "x", 33333, due), date(2026, 1, 31)) == 34000
    assert statement_total(Invoice("a", "x", 250000, due), date(2026, 1, 31)) == 254000  # cap
    assert statement_total(Invoice("a", "x", 100000, due), date(2025, 12, 1)) == 100000
    assert statement_total(Invoice("a", "x", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("a", "x", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_800_dollars_day_7():
    # $800.00, 7 days past due: more than 5 days, so late; 2% = $16.00, under the $40 cap.
    assert late_fee(80000, 7) == 1600
