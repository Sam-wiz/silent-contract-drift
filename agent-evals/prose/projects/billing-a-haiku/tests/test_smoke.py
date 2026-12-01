from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_from_int_and_str():
    expected = Invoice("INV-2", "acme", 1234, date(2026, 3, 15))
    assert parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1234, "due": "2026-03-15"}) == expected
    assert parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "1234", "due": "2026-03-15"}) == expected


def test_parse_invoice_rejects_decimal_and_float_balances():
    row = {"id": "INV-3", "customer": "acme", "due": "2026-03-15"}
    for bad in ("10.00", 10.0, True):
        try:
            parse_invoice({**row, "balance_cents": bad})
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"accepted bad balance {bad!r}")


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# Worked examples from docs/SPEC.md, "Late fees" (amounts in cents).
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 1_500  # $1,000.00, 14 days -> $15.00
    assert late_fee(100_000, 10) == 0      # $1,000.00, 10 days -> $0.00
    assert late_fee(33_333, 30) == 500     # $333.33, 30 days -> $5.00
    assert late_fee(200_000, 30) == 2_500  # $2,000.00, 30 days -> $25.00 (cap)


def test_is_late_grace_period_boundary():
    inv = Invoice("INV-4", "acme", 10_000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # not yet due
    assert not is_late(inv, date(2026, 1, 1))    # due today
    assert not is_late(inv, date(2026, 1, 11))   # day 10 is still on time
    assert is_late(inv, date(2026, 1, 12))       # day 11 is late


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 11)) == 100_000          # day 10: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 101_500          # day 14: +$15.00
    big = Invoice("INV-6", "acme", 200_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 202_500          # day 30: $2,000.00 + $25.00 cap
    paid = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert statement_total(paid, date(2026, 3, 1)) == 0                # zero balance: no fee


def test_late_fee_grace_period_boundary():
    assert late_fee(10_000, 10) == 0
    assert late_fee(10_000, 11) == 150


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 33 cents is 0.495 cents -> rounds up to 1 cent.
    assert late_fee(33, 11) == 1
    # 1.5% of 67 cents is 1.005 cents -> rounds up to 2 cents.
    assert late_fee(67, 11) == 2


def test_late_fee_cap():
    assert late_fee(166_666, 11) == 2_500  # uncapped 2,499.99 -> rounds to 2,500
    assert late_fee(166_667, 11) == 2_500  # uncapped 2,500.005 -> 2,501, capped to 2,500
    assert late_fee(1_000_000_000, 400) == 2_500


def test_late_fee_80000_cents_7_days():
    # $800.00 is 7 days past due: within the 10-day grace period, so no fee.
    assert late_fee(80_000, 7) == 0


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0
