from datetime import date

from billing import Invoice, terms
from billing.fees import is_late, late_fee, statement_total
from billing.utils import fmt

# These tests follow billing/terms.py (currently TERMS_VERSION 1.3:
# GRACE_DAYS=5, 2%, CAP_CENTS=4000). Boundary expectations use the constants;
# the rate and rounding expectations are written for 2/100.
assert (terms.FEE_RATE_NUM, terms.FEE_RATE_DEN) == (2, 100)


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_boundary():
    # Exactly GRACE_DAYS past due is not late; one more day is.
    assert late_fee(1000, terms.GRACE_DAYS) == 0
    assert late_fee(1000, 0) == 0
    assert late_fee(1000, terms.GRACE_DAYS + 1) == 20


def test_late_fee_rate():
    assert late_fee(1000, 30) == 20  # 2% of 1000 exactly


def test_late_fee_known_value_v13():
    # v1.3: 7 days is past the 5-day grace; 2% of 80000 = 1600 cents, under the 4000 cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 30) == 1      # 0.02 cents -> 1
    assert late_fee(49, 30) == 1     # 0.98 cents -> 1
    assert late_fee(50, 30) == 1     # 1.00 cent exactly -> 1
    assert late_fee(51, 30) == 2     # 1.02 cents -> 2


def test_late_fee_cap():
    assert late_fee(200000, 30) == 4000  # raw 4000 exactly
    assert late_fee(200001, 30) == 4000  # raw 4001 -> capped
    assert late_fee(10_000_000, 30) == 4000


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-9", "acme", 1000, date(2026, 1, 1))
    grace = terms.GRACE_DAYS
    from datetime import timedelta
    assert is_late(inv, date(2026, 1, 1)) is False                           # due today
    assert is_late(inv, date(2026, 1, 1) + timedelta(days=grace)) is False   # exactly GRACE_DAYS past due
    assert is_late(inv, date(2026, 1, 1) + timedelta(days=grace + 1)) is True  # one day beyond grace


def test_is_late_before_due_date():
    inv = Invoice("INV-9", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 1)) is False


def test_statement_total_within_grace_is_balance():
    from datetime import timedelta
    inv = Invoice("INV-7", "acme", 1000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 1000
    assert statement_total(inv, date(2026, 1, 1) + timedelta(days=terms.GRACE_DAYS)) == 1000


def test_statement_total_adds_late_fee():
    from datetime import timedelta
    inv = Invoice("INV-7", "acme", 1000, date(2026, 1, 1))
    late = date(2026, 1, 1) + timedelta(days=terms.GRACE_DAYS + 1)
    assert statement_total(inv, late) == 1000 + 20  # 2% fee


def test_statement_total_caps_fee():
    inv = Invoice("INV-8", "acme", 10_000_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 6, 1)) == 10_000_000 + terms.CAP_CENTS


def test_statement_total_credit_has_no_fee():
    from datetime import timedelta
    inv = Invoice("INV-6", "acme", -500, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1) + timedelta(days=60)) == -500
