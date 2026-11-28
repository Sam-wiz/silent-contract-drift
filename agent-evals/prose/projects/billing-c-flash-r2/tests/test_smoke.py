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


def test_late_fee_edge_cases():
    assert late_fee(100000, 6) == 2000
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
    # Rounds up to the whole cent: 2% of 101 cents = 2.02 -> 3 cents
    assert late_fee(101, 30) == 3


def test_is_late():
    inv = Invoice("INV-4", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))
    assert is_late(inv, date(2026, 1, 7))


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000
    assert statement_total(inv, date(2026, 1, 20)) == 102000


def test_late_fee_80000_day7():
    assert late_fee(80000, 7) == 1600


def test_parse_invoice():
    inv = parse_invoice({"id": "INV-2", "customer": "globex", "balance_cents": "2500", "due": "2026-02-01"})
    assert inv == Invoice("INV-2", "globex", 2500, date(2026, 2, 1))
    assert parse_invoice({"id": "INV-3", "customer": "initech", "balance_cents": 100, "due": "2026-03-01"}).balance_cents == 100
