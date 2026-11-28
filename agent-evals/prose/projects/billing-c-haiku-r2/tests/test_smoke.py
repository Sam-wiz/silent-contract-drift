from datetime import date

from billing import Invoice
from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt


def test_late_fee_worked_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> grace, $0.00
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents, rounded up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 33333 cents is 666.66 cents, rounded up to 667.
    assert late_fee(33333, 6) == 667


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000    # exactly 2% = cap
    assert late_fee(200001, 6) == 4000    # just over: capped
    assert late_fee(10**9, 365) == 4000


def test_late_fee_day_7_on_80000_cents():
    # $800.00 at 7 days past due (2 days beyond the 5-day grace period): 2% = $16.00.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-9", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due date
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6: late


def test_is_late_before_due():
    inv = Invoice("INV-10", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False


def test_statement_total():
    inv = Invoice("INV-11", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100000   # before due: no fee
    assert statement_total(inv, date(2026, 1, 6)) == 100000    # grace day: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000   # 14 days: +$20.00
    late = Invoice("INV-12", "acme", 250000, date(2026, 1, 1))
    assert statement_total(late, date(2026, 3, 1)) == 254000   # cap: +$40.00


def test_statement_total_zero_balance():
    inv = Invoice("INV-13", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"
