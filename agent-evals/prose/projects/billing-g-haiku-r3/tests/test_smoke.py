from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Late-fee worked examples from docs/SPEC.md v1.3 ("Late fees").
def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> grace, $0.00
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67 (6.6666 rounds up)
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000    # first day that is late


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1            # 0.02 cents -> 1 cent
    assert late_fee(49, 6) == 1           # 0.98 cents -> 1 cent
    assert late_fee(50, 6) == 1           # exactly 1 cent
    assert late_fee(51, 6) == 2           # 1.02 cents -> 2 cents


def test_late_fee_cap_boundary():
    # 2% of $2,000.00 = exactly $40.00 (the cap)
    assert late_fee(200000, 30) == 4000
    # 2% of $1,999.99 = 3999.98 cents -> rounds up to 4000
    assert late_fee(199999, 30) == 4000
    # 2% of $2,000.01 = 4000.02 cents -> rounds up to 4001, capped at 4000
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 365) == 4000


def test_late_fee_80000_at_7_days():
    # $800.00, 7 days past due (late), 2% = $16.00 = 1600 cents (under the cap)
    assert late_fee(80000, 7) == 1600


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))   # due day
    assert not is_late(inv, date(2025, 12, 31)) # before due
    assert not is_late(inv, date(2026, 1, 6))   # 5 days past due: still on time
    assert is_late(inv, date(2026, 1, 7))       # 6 days past due: late


def test_statement_total_spec_examples():
    due = date(2026, 1, 1)
    # $1,000.00 at 14 days past due: $1,000.00 + $20.00
    assert statement_total(Invoice("A", "acme", 100000, due), date(2026, 1, 15)) == 102000
    # $1,000.00 at 5 days past due: grace, no fee
    assert statement_total(Invoice("B", "acme", 100000, due), date(2026, 1, 6)) == 100000
    # $333.33 at 30 days past due: $333.33 + $6.67
    assert statement_total(Invoice("C", "acme", 33333, due), date(2026, 1, 31)) == 34000
    # $2,500.00 at 30 days past due: $2,500.00 + $40.00 (cap)
    assert statement_total(Invoice("D", "acme", 250000, due), date(2026, 1, 31)) == 254000


def test_statement_total_no_fee_when_not_owed():
    due = date(2026, 1, 1)
    # zero balance: nothing owed even when late
    assert statement_total(Invoice("E", "acme", 0, due), date(2026, 3, 1)) == 0
    # credit balance: no fee added
    assert statement_total(Invoice("F", "acme", -5000, due), date(2026, 3, 1)) == -5000


def test_is_late_matches_late_fee_grace():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    for days in range(0, 12):
        as_of = date.fromordinal(inv.due.toordinal() + days)
        assert is_late(inv, as_of) == (late_fee(inv.balance_cents, days) > 0)
