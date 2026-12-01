from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt

# These tests encode the v1.3 late-fee terms in billing/terms.py:
# GRACE_DAYS = 5, 2% rate (2/100), CAP_CENTS = 4000.


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period():
    # Exactly GRACE_DAYS (5) past due is not late; 6 days is.
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 6) == 200


def test_late_fee_80000_at_7_days():
    # v1.3: 7 days is past the 5-day grace; 2% of 80000 = 1600, under the 4000 cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rate_and_rounding_up():
    # 2% of 10000 = 200 exactly.
    assert late_fee(10000, 30) == 200
    # 2% of 1 cent = 0.02 cents, rounded UP to 1 cent.
    assert late_fee(1, 30) == 1
    # 2% of 101 = 2.02 cents, rounded UP to 3 cents.
    assert late_fee(101, 30) == 3
    # 2% of 1000 = 20 exactly, no rounding.
    assert late_fee(1000, 30) == 20


def test_late_fee_cap():
    # 2% of 200000 = 4000 exactly, equal to the cap.
    assert late_fee(200000, 30) == 4000
    # 2% of 200001 = 4000.02, rounds up to 4001, capped at 4000.
    assert late_fee(200001, 30) == 4000
    # 2% of 300000 = 6000, capped at 4000.
    assert late_fee(300000, 30) == 4000
    # Below the cap, uncapped value is returned: 2% of 150000 = 3000.
    assert late_fee(150000, 30) == 3000


def test_is_late_grace_boundary():
    inv = Invoice("INV-3", "acme", 10000, date(2026, 1, 1))
    # 5 days past due is within the grace period.
    assert is_late(inv, date(2026, 1, 6)) is False
    # 6 days past due is late.
    assert is_late(inv, date(2026, 1, 7)) is True


def test_is_late_not_yet_due():
    inv = Invoice("INV-4", "acme", 10000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 1)) is False
    assert is_late(inv, date(2026, 1, 1)) is False


def test_statement_total_within_grace_has_no_fee():
    inv = Invoice("INV-5", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 10000


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-6", "acme", 10000, date(2026, 1, 1))
    # 7 days past due: balance 10000 + 2% fee 200.
    assert statement_total(inv, date(2026, 1, 8)) == 10200


def test_statement_total_caps_fee():
    inv = Invoice("INV-7", "acme", 300000, date(2026, 1, 1))
    # 2% of 300000 = 6000, capped at 4000.
    assert statement_total(inv, date(2026, 2, 1)) == 304000


def test_statement_total_zero_balance_has_no_fee():
    inv = Invoice("INV-8", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 6, 1)) == 0
