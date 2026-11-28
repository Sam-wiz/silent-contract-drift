from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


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


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    # 2% of 1 cent = 0.02 cents -> rounds up to 1 cent
    assert late_fee(1, 6) == 1
    # 2% of 101 cents = 2.02 -> 3
    assert late_fee(101, 6) == 3
    # exact: 2% of 200 cents = 4
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    # 2% of 200000 = 4000 (exactly at cap)
    assert late_fee(200000, 30) == 4000
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 30) == 4000
    # just below cap: 2% of 199950 = 3999
    assert late_fee(199950, 30) == 3999


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(12345, 30), int)


def test_is_late_boundary():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, date(2026, 1, 1))  # day 0
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert is_late(inv, date(2026, 3, 1))


def test_is_late_agrees_with_late_fee():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    for day in range(0, 20):
        as_of = date.fromordinal(inv.due.toordinal() + day)
        assert is_late(inv, as_of) == (late_fee(inv.balance_cents, day) > 0)


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5, on time
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14
    assert statement_total(inv, date(2025, 12, 1)) == 100000  # before due
    assert statement_total(Invoice("I", "a", 33333, due), date(2026, 1, 31)) == 34000
    assert statement_total(Invoice("I", "a", 250000, due), date(2026, 1, 31)) == 254000  # cap


def test_statement_total_nonpositive_balance():
    due = date(2026, 1, 1)
    assert statement_total(Invoice("I", "a", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("I", "a", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_800_dollars_7_days():
    # Late (7 > 5 days); 2% of $800.00 = $16.00, under the $40.00 cap.
    assert late_fee(80000, 7) == 1600
