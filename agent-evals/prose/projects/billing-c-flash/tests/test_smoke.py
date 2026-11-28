from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2000      # $20.00
    assert late_fee(100_000, 5) == 0          # day 5 still on time
    assert late_fee(33_333, 30) == 667        # $6.67 (rounds up)
    assert late_fee(250_000, 30) == 4000      # capped at $40.00


def test_late_fee_80000_seven_days():
    assert late_fee(80000, 7) == 1600


def test_is_late():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))      # day 6: late
    assert not is_late(inv, date(2025, 12, 31))


def test_statement_total():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100_000   # on time
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # +$20.00 fee


def test_parse_invoice():
    inv = parse_invoice({"id": "INV-2", "customer": "globex",
                         "balance_cents": "5000", "due": "2026-02-01"})
    assert inv == Invoice("INV-2", "globex", 5000, date(2026, 2, 1))


def test_late_fee_edges():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
    assert late_fee(100_000, 6) == 2000       # first late day
    assert late_fee(100_000, 5) == 0
