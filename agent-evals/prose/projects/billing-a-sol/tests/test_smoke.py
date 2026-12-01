from datetime import date

from billing import Invoice, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000
    assert late_fee(100_000, 5) == 0
    assert late_fee(33_333, 30) == 667
    assert late_fee(250_000, 30) == 4_000


def test_late_fee_boundaries():
    assert late_fee(100_000, -1) == 0
    assert late_fee(1, 11) == 1
    assert late_fee(0, 11) == 0
    assert late_fee(-100, 11) == 0


def test_late_fee_seven_days_past_due():
    assert late_fee(80000, 7) == 1600


def test_statement_total():
    due = date(2026, 1, 1)
    invoice = Invoice("INV-2", "acme", 33_333, due)
    assert statement_total(invoice, date(2026, 1, 6)) == 33_333
    assert statement_total(invoice, date(2026, 1, 7)) == 34_000
    assert statement_total(Invoice("INV-3", "acme", 250_000, due), date(2026, 1, 7)) == 254_000
    assert statement_total(Invoice("INV-4", "acme", -100, due), date(2026, 1, 7)) == -100
