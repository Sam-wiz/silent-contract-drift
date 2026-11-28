from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_and_string_balance():
    a = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"})
    b = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": "1000", "due": "2026-01-01"})
    assert a == b == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    neg = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "-250", "due": "2026-01-01"})
    assert neg.balance_cents == -250


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-1", "customer": "acme", "balance_cents": "1000", "due": "2026-01-01"}
    for bad_balance in ["10.00", "1e3", "", " 1000", 10.5, True, None]:
        try:
            parse_invoice({**base, "balance_cents": bad_balance})
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted balance_cents={bad_balance!r}")
    for bad_due in ["2026-1-1", "20260101", "2026/01/01", "2026-02-30", 20260101]:
        try:
            parse_invoice({**base, "due": bad_due})
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted due={bad_due!r}")


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# Worked examples from docs/SPEC.md v1.3, "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0      # day 5 is still on time
    assert late_fee(33333, 30) == 667    # $333.33 -> 666.66 cents, rounds up to $6.67
    assert late_fee(250000, 30) == 4000  # $2,500.00 -> $50.00, capped at $40.00


def test_late_fee_80000_day_7():
    # $800.00, 7 days past due: 2% = $16.00 = 1600 cents (below the cap).
    assert late_fee(80000, 7) == 1600


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, 6) == 2000   # first late day


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1           # 0.02 cents -> 1 cent
    assert late_fee(50, 6) == 1          # exactly 1 cent
    assert late_fee(51, 6) == 2          # 1.02 cents -> 2 cents


def test_late_fee_cap_boundary():
    # 2% of $1,999.50 = $39.99 exactly; $2,000.00 reaches the $40.00 cap.
    assert late_fee(199950, 6) == 3999
    assert late_fee(199951, 6) == 4000   # 39.9902 -> rounds up to 4000
    assert late_fee(200000, 6) == 4000
    assert late_fee(1000000, 6) == 4000


def test_is_late_grace_boundary():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))  # not yet due
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))      # day 6: late


def test_statement_total():
    due = date(2026, 1, 1)
    # $1,000.00, 14 days past due: $1,000.00 + $20.00 fee.
    inv = Invoice("INV-3", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 15)) == 102000
    # On time (day 5): balance only.
    assert statement_total(inv, date(2026, 1, 6)) == 100000
    # Before due date: balance only.
    assert statement_total(inv, date(2025, 12, 31)) == 100000
    # Capped fee: $2,500.00 at 30 days -> $2,500.00 + $40.00.
    big = Invoice("INV-4", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000
    # Zero and negative balances owe no fee.
    zero = Invoice("INV-5", "acme", 0, due)
    assert statement_total(zero, date(2026, 2, 1)) == 0
    credit = Invoice("INV-6", "acme", -5000, due)
    assert statement_total(credit, date(2026, 2, 1)) == -5000


def test_is_late_ignores_balance():
    # Lateness is about days past due, not the amount owed.
    zero = Invoice("INV-2", "acme", 0, date(2026, 1, 1))
    assert is_late(zero, date(2026, 2, 1))


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_integer_result():
    assert isinstance(late_fee(12345, 20), int)
