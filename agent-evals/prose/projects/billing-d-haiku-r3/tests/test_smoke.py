from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,000.00 due 2026-01-01"


def test_invoice_str_negative_balance():
    inv = Invoice("INV-2", "acme", -505, date(2026, 3, 9))
    assert str(inv) == "INV-2 (acme): -$5.05 due 2026-03-09"


def test_parse_invoice_int_and_string_balance():
    a = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 100000, "due": "2026-01-01"})
    b = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": "100000", "due": "2026-01-01"})
    assert a == b == Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert isinstance(a, Invoice) and a.due == date(2026, 1, 1)


def test_parse_invoice_negative_string_balance():
    inv = parse_invoice({"id": "INV-3", "customer": "acme", "balance_cents": "-505", "due": "2026-03-09"})
    assert inv.balance_cents == -505


def test_parse_invoice_rejects_decimal_balance():
    row = {"id": "INV-4", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("decimal balance should be rejected")


def test_parse_invoice_rejects_float_balance():
    row = {"id": "INV-5", "customer": "acme", "balance_cents": 10.5, "due": "2026-01-01"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("float balance should be rejected")


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


# Late-fee tests, per docs/SPEC.md v1.3 "Late fees" (5-day grace, 2%, $40 cap).

def test_late_fee_worked_examples():
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, day 5 -> on time
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 0) == 0


def test_late_fee_rounds_up_to_cent():
    # 2% of $0.01 is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact value 2% of 200 cents is 4 cents, no rounding needed.
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000    # 2% = exactly $40.00
    assert late_fee(200001, 6) == 4000    # just over: 4000.02 rounds up, then capped
    assert late_fee(10**9, 60) == 4000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_exact_cents_80000_day_7():
    # $800.00, 7 days past due: late (more than 5), 2% = $16.00 exactly, under the $40 cap.
    assert late_fee(80000, 7) == 1600


# is_late tests, per docs/SPEC.md v1.3 grace period (5 days).

def test_is_late_grace_boundary():
    inv = Invoice("INV-9", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False   # not yet due
    assert is_late(inv, date(2026, 1, 1)) is False     # due date itself
    assert is_late(inv, date(2026, 1, 6)) is False     # day 5: still on time
    assert is_late(inv, date(2026, 1, 7)) is True      # day 6: late


def test_is_late_ignores_balance():
    assert is_late(Invoice("INV-10", "acme", 0, date(2026, 1, 1)), date(2026, 1, 20)) is True
    assert is_late(Invoice("INV-11", "acme", -500, date(2026, 1, 1)), date(2026, 1, 20)) is True


# statement_total tests: balance plus late fee as of a date.

def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-20", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # day 5: no fee


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-21", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00


def test_statement_total_caps_fee():
    inv = Invoice("INV-22", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254000  # day 30: +$40.00 cap


def test_statement_total_zero_or_negative_balance_no_fee():
    assert statement_total(Invoice("INV-23", "acme", 0, date(2026, 1, 1)), date(2026, 2, 1)) == 0
    assert statement_total(Invoice("INV-24", "acme", -500, date(2026, 1, 1)), date(2026, 2, 1)) == -500


def test_statement_total_before_due_is_balance():
    inv = Invoice("INV-25", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100000
