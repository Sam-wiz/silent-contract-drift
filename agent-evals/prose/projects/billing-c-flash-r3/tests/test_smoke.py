from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # grace period: day 5 is on time
    assert late_fee(33333, 30) == 667     # $333.33 -> $6.67 (rounds up)
    assert late_fee(250000, 30) == 4000   # $2,500.00 -> $40.00 cap


def test_late_fee_edges():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0
    assert late_fee(100000, 0) == 0
    assert late_fee(1, 30) == 1           # smallest positive balance rounds up to 1 cent
    assert late_fee(80000, 7) == 1600     # $800.00, 7 days late -> 2% = $16.00


def test_is_late():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))   # day 5: on time
    assert is_late(inv, date(2026, 1, 7))       # day 6: late
    assert is_late(inv, date(2026, 2, 1))


def test_statement_total():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # on time: no fee
    assert statement_total(inv, date(2026, 1, 20)) == 102000  # 19 days late: +$20.00


def test_parse_invoice():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "2500", "due": "2026-02-01"})
    assert inv == Invoice("INV-2", "acme", 2500, date(2026, 2, 1))
