from datetime import date

from billing import Invoice
from billing import statement_total
from billing.fees import is_late, late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_balance():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-03-15"})
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 3, 15))


def test_parse_invoice_string_balance():
    inv = parse_invoice({"id": "INV-3", "customer": "acme", "balance_cents": "-1234", "due": "2026-03-15"})
    assert inv.balance_cents == -1234
    assert isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_fractional_balance():
    row = {"id": "INV-4", "customer": "acme", "balance_cents": "12.50", "due": "2026-03-15"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for fractional cents")


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 acme $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_late_fee_worked_examples():
    # Worked examples from docs/SPEC.md, "Late fees" (v1.3).
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents, which rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents, which rounds up to 2 cents.
    assert late_fee(67, 6) == 2


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000    # exactly 2% = 4000, at the cap
    assert late_fee(200001, 6) == 4000    # 2% is 4000.02, rounded up and capped
    assert late_fee(10**9, 60) == 4000


def test_late_fee_80000_cents_7_days():
    # $800.00 at 2% is exactly $16.00; 7 days is past the 5-day grace period.
    assert late_fee(80000, 7) == 1600


def test_late_fee_no_fee_on_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-5", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # on due date
    assert is_late(inv, date(2026, 1, 6)) is False   # 5 days past: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # 6 days past: late


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-7", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # 5 days: no fee


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-8", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days: +$20.00


def test_statement_total_capped_fee():
    inv = Invoice("INV-9", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254000  # 30 days: +$40.00 cap


def test_statement_total_zero_balance_has_no_fee():
    inv = Invoice("INV-10", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 2, 1)) == 0


def test_is_late_before_due_date():
    inv = Invoice("INV-6", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 20)) is False
