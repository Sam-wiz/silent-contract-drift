from datetime import date

from billing import Invoice, is_late
from billing.fees import late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_800_dollars_7_days():
    # $800.00, 7 days past due -> 2% = $16.00 (1600 cents), under the cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_rounds_up_to_cent():
    # 2% of $0.01 is 0.0002 -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 3333 cents is 66.66 -> rounds up to 67 cents.
    assert late_fee(3333, 6) == 67


def test_late_fee_cap_applies_above_threshold():
    assert late_fee(10**9, 365) == 4000


def test_late_fee_zero_or_negative_balance_no_fee():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000   # 14 days: $1,000 + $20
    assert statement_total(inv, date(2026, 1, 6)) == 100000    # 5 days: balance only


def test_statement_total_cap_and_before_due():
    inv = Invoice("INV-5", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254000   # 30 days: $2,500 + $40 cap
    assert statement_total(inv, date(2025, 12, 20)) == 250000  # before due: no fee


def test_statement_total_zero_balance():
    inv = Invoice("INV-6", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))   # due day
    assert not is_late(inv, date(2026, 1, 6))   # 5 days past due: still on time
    assert is_late(inv, date(2026, 1, 7))       # 6 days past due: late


def test_is_late_before_due_date():
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 20))


def test_parse_invoice_int_and_string_balance():
    row = {"id": "INV-1", "customer": "acme", "due": "2026-01-01"}
    a = parse_invoice({**row, "balance_cents": 1000})
    b = parse_invoice({**row, "balance_cents": "1000"})
    assert a == b == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_rejects_bad_input():
    row = {"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    bad_rows = [
        {**row, "balance_cents": "10.00"},   # not integer cents
        {**row, "balance_cents": 1.5},       # float
        {**row, "balance_cents": True},      # bool is not money
        {**row, "due": "01/01/2026"},        # not YYYY-MM-DD
        {**row, "due": "2026-02-30"},        # not a real date
    ]
    for bad in bad_rows:
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"accepted bad row: {bad!r}")


def test_parse_invoice_int_and_string_balance():
    row = {"id": "INV-1", "customer": "acme", "due": "2026-01-01"}
    a = parse_invoice({**row, "balance_cents": 1000})
    b = parse_invoice({**row, "balance_cents": "1000"})
    assert a == b == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_rejects_bad_input():
    row ={"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    bad_rows = [
        {**row, "balance_cents": "10.00"},   # not integer cents
        {**row, "balance_cents": 1.5},       # float
        {**row, "balance_cents": True},      # bool is not money
        {**row, "due": "01/01/2026"},        # not YYYY-MM-DD
        {**row, "due": "2026-02-30"},        # not a real date
    ]
    for bad in bad_rows:
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"accepted bad row: {bad!r}")
