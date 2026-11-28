from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"


def test_parse_invoice_int_and_str_balance():
    a = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"})
    b = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": "1000", "due": "2026-01-01"})
    assert a == b == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_negative_string_balance():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "-250", "due": "2026-03-04"})
    assert inv.balance_cents == -250
    assert inv.due == date(2026, 3, 4)


def test_parse_invoice_rejects_decimal_balance():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("decimal balance should be rejected")


def test_parse_invoice_rejects_bad_date():
    for bad in ["01/02/2026", "2026-1-2", "2026-02-30", 20260101]:
        row = {"id": "INV-4", "customer": "acme", "balance_cents": 1, "due": bad}
        try:
            parse_invoice(row)
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"bad date should be rejected: {bad!r}")


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == "Invoice(id='INV-1', customer='acme', balance_cents=1000, due=datetime.date(2026, 1, 1))"


# Worked examples from docs/SPEC.md, "Late fees".
def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 1_500      # $1,000.00, 14 days -> $15.00
    assert late_fee(100_000, 10) == 0          # $1,000.00, 10 days -> $0.00 (grace)
    assert late_fee(33_333, 30) == 500         # $333.33, 30 days -> $5.00
    assert late_fee(200_000, 30) == 2_500      # $2,000.00, 30 days -> $25.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 10) == 0
    assert late_fee(100_000, 11) == 1_500      # first late day


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 67 cents is 1.005 cents -> rounds up to 2 cents.
    assert late_fee(67, 11) == 2
    # Exact value: 1.5% of 200 cents is exactly 3 cents, no rounding up.
    assert late_fee(200, 11) == 3


def test_late_fee_cap():
    assert late_fee(166_667, 11) == 2_500      # just over the cap threshold
    assert late_fee(10_000_000, 365) == 2_500


def test_is_late_grace_boundary():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False    # due day
    assert is_late(inv, date(2026, 1, 11)) is False   # day 10: still on time
    assert is_late(inv, date(2026, 1, 12)) is True    # day 11: late


def test_is_late_before_due_date():
    inv = Invoice("INV-6", "acme", 100_000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 1)) is False


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 100_000, due)
    assert statement_total(inv, date(2026, 1, 11)) == 100_000            # day 10: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 100_000 + 1_500    # day 14: $15.00 fee
    big = Invoice("INV-8", "acme", 200_000, due)
    assert statement_total(big, date(2026, 1, 31)) == 200_000 + 2_500    # day 30: capped fee


def test_statement_total_no_fee_for_credit_balance():
    inv = Invoice("INV-9", "acme", -500, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == -500


def test_late_fee_v1_3_day_7():
    # docs/SPEC.md v1.3: 5-day grace, 2% fee, $40.00 cap.
    # $800.00 at 7 days past due: late, 2% = 1600 cents, under the cap.
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_no_fee_for_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0
