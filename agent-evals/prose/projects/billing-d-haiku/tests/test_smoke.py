from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt, parse_invoice


def test_parse_invoice_from_int_and_str_balance():
    expected = Invoice("INV-7", "acme", 123456, date(2026, 3, 9))
    assert parse_invoice({"id": "INV-7", "customer": "acme", "balance_cents": 123456, "due": "2026-03-09"}) == expected
    assert parse_invoice({"id": "INV-7", "customer": "acme", "balance_cents": "123456", "due": "2026-03-09"}) == expected


def test_parse_invoice_rejects_decimal_balance():
    try:
        parse_invoice({"id": "INV-8", "customer": "acme", "balance_cents": "10.00", "due": "2026-03-09"})
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for decimal balance")


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Worked examples from docs/SPEC.md (v1.3), "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period_boundary():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000  # first late day


def test_late_fee_rounds_up_to_whole_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 49 cents is 0.98 cents -> rounds up to 1 cent.
    assert late_fee(49, 6) == 1
    # 2% of 50 cents is exactly 1 cent -> no rounding needed.
    assert late_fee(50, 6) == 1
    # 2% of 101 cents is 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, 6) == 3


def test_late_fee_cap_applies_above_threshold():
    # 2% of 199_900 = 3998 cents, below the cap.
    assert late_fee(199_900, 6) == 3_998
    # 2% of 200_001 = 4000.02 -> rounds up to 4001, capped at 4000.
    assert late_fee(200_001, 6) == 4_000
    # Well above: capped.
    assert late_fee(10_000_000, 60) == 4_000


def test_late_fee_80000_cents_day_7():
    # $800.00, 7 days past due: late (> 5 days), 2% = 1600 cents, under the 4000 cap.
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_zero_or_negative_balance_no_fee():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_grace_period_boundary():
    inv = Invoice("INV-2", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))  # due today
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))      # day 6: late


def test_is_late_ignores_balance():
    # Lateness is defined by days past due; a zero balance is late but incurs no fee.
    inv = Invoice("INV-3", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1))
    assert late_fee(inv.balance_cents, 31) == 0


def test_statement_total_adds_late_fee_after_grace():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # 14 days: $1,000 + $20 fee
    assert statement_total(inv, date(2026, 1, 6)) == 100_000   # day 5: no fee yet


def test_statement_total_capped_fee():
    inv = Invoice("INV-5", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254_000  # 30 days: $2,500 + $40 cap


def test_statement_total_no_fee_before_due_or_nonpositive_balance():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100_000  # not yet due
    zero = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 2, 1)) == 0
    credit = Invoice("INV-8", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 2, 1)) == -5_000
