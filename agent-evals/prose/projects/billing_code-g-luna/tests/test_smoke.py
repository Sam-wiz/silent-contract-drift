from datetime import date

from billing import Invoice, is_late, late_fee
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_boundary():
    assert late_fee(10_000, 5) == 0
    assert late_fee(10_000, 6) == 200


def test_late_fee_rounds_up_to_a_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(100, 6) == 2


def test_late_fee_ignores_nonpositive_balances():
    assert late_fee(0, 30) == 0
    assert late_fee(-100, 30) == 0


def test_late_fee_is_capped():
    assert late_fee(1_000_000, 6) == 4_000


def test_late_fee_matches_terms_for_large_balance():
    assert late_fee(80000, 7) == 1600


def test_is_late_uses_current_grace_period():
    invoice = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(invoice, date(2026, 1, 6))
    assert is_late(invoice, date(2026, 1, 7))


def test_is_late_is_independent_of_balance():
    invoice = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(invoice, date(2026, 1, 7))
