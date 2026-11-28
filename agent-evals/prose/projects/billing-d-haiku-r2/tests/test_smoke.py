from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def _raises_value_error(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"


def test_parse_invoice_int_and_string_balance():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    assert parse_invoice(row) == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    row["balance_cents"] = "123456"
    assert parse_invoice(row) == Invoice("INV-2", "acme", 123456, date(2026, 1, 1))


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-3", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"}
    assert _raises_value_error(lambda: parse_invoice(base))  # decimal money string
    assert _raises_value_error(lambda: parse_invoice({**base, "balance_cents": 12.5}))  # float
    assert _raises_value_error(
        lambda: parse_invoice({**base, "balance_cents": "1000", "due": "01/01/2026"}))
    assert _raises_value_error(
        lambda: parse_invoice({**base, "balance_cents": "1000", "due": "20260101"}))


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_late_fee_worked_examples():
    # Worked examples from docs/SPEC.md, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact result is not bumped: 2% of 200 cents is exactly 4 cents.
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    assert late_fee(199999, 6) == 4000    # 2% = 3999.98 -> 4000 exactly
    assert late_fee(200001, 6) == 4000    # 2% = 4000.02 -> 4001, capped to 4000
    assert late_fee(10**9, 365) == 4000


def test_is_late_grace_boundary():
    inv = Invoice("INV-9", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # 0 days
    assert is_late(inv, date(2026, 1, 6)) is False   # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # 6 days: late


def test_is_late_ignores_balance():
    paid = Invoice("INV-10", "acme", 0, date(2026, 1, 1))
    assert is_late(paid, date(2026, 2, 1)) is True


def test_late_fee_no_fee_for_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due (late): 2% = 1600 cents, under the cap.
    assert late_fee(80000, 7) == 1600


def test_statement_total():
    inv = Invoice("INV-11", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # 5 days: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days: +$20.00
    big = Invoice("INV-12", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254000  # 30 days: fee capped at $40.00


def test_statement_total_zero_and_negative_balance():
    paid = Invoice("INV-13", "acme", 0, date(2026, 1, 1))
    assert statement_total(paid, date(2026, 3, 1)) == 0
    credit = Invoice("INV-14", "acme", -5000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -5000
