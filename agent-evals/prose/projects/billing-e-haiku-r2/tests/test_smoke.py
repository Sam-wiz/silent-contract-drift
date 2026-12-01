from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_and_str_balance():
    expected = Invoice("INV-2", "acme", 123456, date(2026, 3, 15))
    assert parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 123456, "due": "2026-03-15"}) == expected
    assert parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "123456", "due": "2026-03-15"}) == expected


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-3", "customer": "acme", "balance_cents": "10.00", "due": "2026-03-15"}
    try:
        parse_invoice(base)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for non-integer cents string")
    try:
        parse_invoice({**base, "balance_cents": "100", "due": "15/03/2026"})
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for bad date")


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100_000, 14) == 2_000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0        # $1,000.00, 5 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 667      # $333.33, 30 days -> $6.67 (rounded up)
    assert late_fee(250_000, 30) == 4_000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2_000    # first late day


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 6_667 cents = 133.34 cents -> 134 cents.
    assert late_fee(6_667, 6) == 134
    # Exact multiple: 2% of 10_000 cents = 200 cents, no extra rounding.
    assert late_fee(10_000, 6) == 200


def test_late_fee_cap_threshold():
    # 2% of 199_999 cents = 3_999.98 cents -> rounds up to 4_000 (just under cap).
    # 2% of 200_001 cents = 4_000.02 cents -> rounds up to 4_001 -> capped at 4_000.
    assert late_fee(199_999, 6) == 4_000
    assert late_fee(200_001, 6) == 4_000
    assert late_fee(10_000_000, 365) == 4_000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_late_fee_80000_cents_7_days():
    # $800.00, 7 days past due -> 2% = $16.00 (under the cap).
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 100_000, date(2026, 3, 1))
    assert is_late(inv, date(2026, 3, 1)) is False   # due today
    assert is_late(inv, date(2026, 3, 6)) is False   # day 5: still on time
    assert is_late(inv, date(2026, 3, 7)) is True    # day 6: late


def test_is_late_before_due_date():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 3, 1))
    assert is_late(inv, date(2026, 2, 20)) is False


def test_statement_total_within_grace_is_balance():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 3, 1))
    assert statement_total(inv, date(2026, 2, 20)) == 100_000   # before due
    assert statement_total(inv, date(2026, 3, 1)) == 100_000    # due today
    assert statement_total(inv, date(2026, 3, 6)) == 100_000    # day 5: grace


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-7", "acme", 100_000, date(2026, 3, 1))
    assert statement_total(inv, date(2026, 3, 7)) == 102_000    # day 6: +$20.00
    assert statement_total(inv, date(2026, 3, 15)) == 102_000   # day 14: +$20.00


def test_statement_total_caps_fee():
    inv = Invoice("INV-8", "acme", 250_000, date(2026, 3, 1))
    assert statement_total(inv, date(2026, 4, 1)) == 254_000    # day 31: +$40.00 cap


def test_statement_total_zero_balance_has_no_fee():
    inv = Invoice("INV-9", "acme", 0, date(2026, 3, 1))
    assert statement_total(inv, date(2026, 6, 1)) == 0
