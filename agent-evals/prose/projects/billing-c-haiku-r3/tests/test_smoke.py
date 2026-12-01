from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_and_str_balance():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-03-15"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 3, 15))
    row["balance_cents"] = "1000"
    assert parse_invoice(row) == inv


def test_parse_invoice_rejects_float_balance():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": "10.50", "due": "2026-03-15"}
    for bad in ("10.50", 10.5):
        row["balance_cents"] = bad
        try:
            parse_invoice(row)
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"accepted float-like balance {bad!r}")


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123_456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# Worked examples from docs/SPEC.md v1.3, "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact value, no rounding: 2% of 50 cents is exactly 1 cent.
    assert late_fee(50, 6) == 1


def test_late_fee_cap():
    assert late_fee(200_000, 6) == 4_000   # exactly at the cap
    assert late_fee(200_001, 6) == 4_000   # just above the cap threshold
    assert late_fee(10_000_000, 365) == 4_000


def test_late_fee_no_fee_for_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, date(2026, 1, 1))    # due date
    assert not is_late(inv, date(2026, 1, 6))    # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))        # day 6: late


def test_is_late_ignores_balance_sign():
    # is_late checks only the date rule; the fee rule excludes zero balances.
    inv = Invoice("INV-5", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 31))
    assert late_fee(inv.balance_cents, 30) == 0


def test_statement_total_grace_period_is_balance_only():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 100_000
    assert statement_total(inv, date(2026, 1, 6)) == 100_000  # day 5


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-7", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102_000  # day 14: +$20.00


def test_statement_total_caps_fee():
    inv = Invoice("INV-8", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 254_000  # day 30: +$40.00 cap


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due (late): 2% = $16.00.
    assert late_fee(80_000, 7) == 1_600


def test_statement_total_zero_or_negative_balance_has_no_fee():
    zero = Invoice("INV-9", "acme", 0, date(2026, 1, 1))
    neg = Invoice("INV-10", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 1, 31)) == 0
    assert statement_total(neg, date(2026, 1, 31)) == -5_000
