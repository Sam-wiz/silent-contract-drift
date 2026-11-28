from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from billing.fees import late_fee


def test_late_fee_worked_examples():
    assert late_fee(100_000, 14) == 1500  # $1,000.00, 14 days -> $15.00
    assert late_fee(100_000, 10) == 0  # $1,000.00, 10 days -> $0.00
    assert late_fee(33_333, 30) == 500  # $333.33, 30 days -> $5.00 (rounded up)
    assert late_fee(200_000, 30) == 2500  # $2,000.00, 30 days -> $25.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 10) == 0
    assert late_fee(100_000, 11) == 1500


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents, which rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 67 cents is 1.005 cents, which rounds up to 2 cents.
    assert late_fee(67, 11) == 2


def test_late_fee_cap_applies_above_threshold():
    assert late_fee(166_667, 11) == 2500  # 1.5% is 2500.005 cents, capped
    assert late_fee(10_000_000, 365) == 2500


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_late_fee_not_late():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, -3) == 0


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


from billing.utils import parse_invoice


def test_parse_invoice_from_string_balance():
    row = {"id": "INV-1", "customer": "acme", "balance_cents": "123456", "due": "2026-01-31"}
    assert parse_invoice(row) == Invoice("INV-1", "acme", 123456, date(2026, 1, 31))


def test_parse_invoice_from_int_balance():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 500, "due": "2026-02-01"}
    inv = parse_invoice(row)
    assert inv.balance_cents == 500 and inv.due == date(2026, 2, 1)


def test_parse_invoice_rejects_decimal_balance():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": "10.50", "due": "2026-02-01"}
    try:
        parse_invoice(row)
    except ValueError:
        return
    raise AssertionError("expected ValueError for decimal balance string")


def test_parse_invoice_rejects_bad_date():
    row = {"id": "INV-4", "customer": "acme", "balance_cents": 1, "due": "01/31/2026"}
    try:
        parse_invoice(row)
    except ValueError:
        return
    raise AssertionError("expected ValueError for non-ISO date")


from datetime import timedelta

from billing import is_late


def test_is_late_grace_boundary():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False  # due date
    assert is_late(inv, date(2026, 1, 11)) is False  # day 10: still on time
    assert is_late(inv, date(2026, 1, 12)) is True  # day 11: late


def test_is_late_before_due_date():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 1)) is False


def test_is_late_ignores_balance():
    inv = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, inv.due + timedelta(days=30)) is True


from billing import statement_total


def test_statement_total_not_late_is_balance():
    inv = Invoice("INV-8", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 11)) == 100_000  # day 10: no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-9", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 101_500  # day 14: $15.00 fee


def test_statement_total_fee_cap():
    inv = Invoice("INV-10", "acme", 200_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 202_500  # day 30: $2,000 + $25.00 cap


def test_statement_total_zero_balance_no_fee():
    inv = Invoice("INV-11", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0


def test_late_fee_current_spec_7_days():
    # docs/SPEC.md (5-day grace, 2% fee, $40 cap): 7 days past due is late,
    # and 2% of 80000 cents is 1600 cents.
    assert late_fee(80_000, 7) == 1600
