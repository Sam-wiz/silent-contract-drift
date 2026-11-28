from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def _row(**overrides):
    row = {"id": "INV-1", "customer": "acme", "balance_cents": 1234, "due": "2026-01-05"}
    row.update(overrides)
    return row


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_late_fee_spec_examples():
    # SPEC.md v1.3 worked examples
    assert late_fee(100_000, 14) == 2_000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # day 5 is still on time
    assert late_fee(33_333, 30) == 667     # $333.33 -> $6.67 (rounded up)
    assert late_fee(250_000, 30) == 4_000  # $2,500.00 -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 6) == 2_000   # first late day
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, -5) == 0      # not yet due


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-50_000, 30) == 0


def test_late_fee_80000_cents_day_7():
    # $800.00, 7 days past due (late): 2% = $16.00 = 1600 cents, under the cap.
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1             # 0.02 cents -> 1 cent
    assert late_fee(67, 6) == 2            # 1.34 cents -> 2 cents
    assert late_fee(66_667, 6) == 1_334    # 1333.34 cents -> 1334 cents


def test_late_fee_cap_applies_at_threshold():
    assert late_fee(199_950, 6) == 3_999   # exactly 3999 cents, under cap
    assert late_fee(199_951, 6) == 4_000   # 3999.02 cents -> rounded up to cap
    assert late_fee(500_000, 30) == 4_000  # far over cap


def test_is_late_grace_boundary():
    inv = Invoice("INV-9", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due date
    assert not is_late(inv, date(2026, 1, 1))    # due date itself
    assert not is_late(inv, date(2026, 1, 6))    # day 5 is still on time
    assert is_late(inv, date(2026, 1, 7))        # day 6 is late


def test_statement_total():
    inv = Invoice("INV-7", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 20)) == 100_000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100_000    # day 5, no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102_000   # day 14: $1,000 + $20
    big = Invoice("INV-8", "acme", 250_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 254_000   # capped $40 fee


def test_statement_total_negative_balance_has_no_fee():
    inv = Invoice("INV-6", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == -5_000


def test_parse_invoice_int_and_string_balance():
    a = parse_invoice(_row(balance_cents=1234))
    b = parse_invoice(_row(balance_cents="1234"))
    assert a == b == Invoice("INV-1", "acme", 1234, date(2026, 1, 5))


def test_parse_invoice_rejects_bad_values():
    bad_rows = [
        _row(balance_cents="12.34"),
        _row(balance_cents=12.34),
        _row(balance_cents=True),
        _row(due="2026-1-5"),
        _row(due="20260105"),
        _row(due="2026-02-30"),
    ]
    for bad in bad_rows:
        try:
            parse_invoice(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
