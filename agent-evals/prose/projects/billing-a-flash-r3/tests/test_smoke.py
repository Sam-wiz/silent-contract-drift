from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 1_500   # $1,000.00 → $15.00
    assert late_fee(100_000, 10) == 0       # day 10 still on time
    assert late_fee(33_333, 30) == 500      # $333.33 → $5.00
    assert late_fee(200_000, 30) == 2_500   # $2,000.00 → $25.00 cap


def test_late_fee_edges():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 11) == 1_500
    assert late_fee(80_000, 7) == 0


def test_is_late():
    inv = Invoice("I-1", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 11))  # exactly 10 days: on time
    assert is_late(inv, date(2026, 1, 12))     # 11 days: late
    assert not is_late(inv, date(2025, 12, 31))


def test_statement_total():
    inv = Invoice("I-2", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 11)) == 100_000  # on time
    assert statement_total(inv, date(2026, 1, 15)) == 101_500  # + $15.00 fee
    paid = Invoice("I-3", "acme", 0, date(2026, 1, 1))
    assert statement_total(paid, date(2026, 2, 1)) == 0
