from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt

# Expected values follow billing/terms.py v1.3: GRACE_DAYS=5, 2% fee rate,
# CAP_CENTS=4000.


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_period_is_not_late():
    # Late only when MORE than 5 days past due.
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, -3) == 0


def test_late_fee_first_day_past_grace():
    assert late_fee(10000, 6) == 200  # 2% of $100.00


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 6) == 1  # 0.02 cents -> 1
    assert late_fee(49, 6) == 1  # 0.98 cents -> 1 (floor would be 0)
    assert late_fee(51, 6) == 2  # 1.02 cents -> 2 (floor would be 1)


def test_late_fee_80000_cents_7_days():
    # 7 days is past the 5-day grace; 2% of 80000 cents is exactly 1600 (under the cap).
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance_has_no_fee():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_late_fee_capped():
    assert late_fee(1_000_000, 6) == 4000
    assert late_fee(200001, 6) == 4000  # 4000.02 cents -> 4001 -> capped
    assert late_fee(199900, 6) == 3998  # under cap, unchanged


def test_is_late_follows_grace_period():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False
    assert is_late(inv, date(2026, 1, 6)) is False  # 5 days past due
    assert is_late(inv, date(2026, 1, 7)) is True  # 6 days past due


def test_is_late_ignores_balance():
    # Lateness is defined by days past due; a zero balance never incurs a fee
    # but is still late under the grace rule.
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1)) is True


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-4", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 10000  # 5 days past due


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-5", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 7)) == 10200  # 6 days, fee 200


def test_statement_total_negative_balance_has_no_fee():
    inv = Invoice("INV-6", "acme", -500, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == -500


def test_statement_total_fee_is_capped():
    inv = Invoice("INV-7", "acme", 1_000_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 1_004_000  # fee capped at 4000
