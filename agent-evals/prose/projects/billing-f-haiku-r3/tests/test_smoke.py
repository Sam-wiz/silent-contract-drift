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
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md (v1.3), "Late fees".
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000  # cap


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 33333 cents is 666.66 cents -> 667.
    assert late_fee(33333, 6) == 667
    # 2% of 1 cent is 0.02 cents -> 1 cent.
    assert late_fee(1, 6) == 1


def test_late_fee_cap():
    assert late_fee(200001, 6) == 4000  # just over the cap threshold
    assert late_fee(10**9, 365) == 4000


def test_late_fee_no_fee_for_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_80000_day_7():
    # $800.00 at 2%, 7 days past due (late), under the $40.00 cap: $16.00.
    assert late_fee(80000, 7) == 1600


def test_late_fee_integer_result():
    assert isinstance(late_fee(100001, 20), int)


def test_is_late_grace_boundary():
    inv = Invoice("INV-4", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))   # due date
    assert not is_late(inv, date(2026, 1, 6))   # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))       # day 6: late


def test_is_late_before_due_date():
    inv = Invoice("INV-5", "acme", 100000, date(2026, 1, 10))
    assert not is_late(inv, date(2026, 1, 1))


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-6", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 6)) == 100000       # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000      # day 14: $20.00 fee
    big = Invoice("INV-7", "acme", 250000, due)
    assert statement_total(big, date(2026, 1, 31)) == 254000      # day 30: capped at $40.00
    neg = Invoice("INV-8", "acme", -5000, due)
    assert statement_total(neg, date(2026, 2, 1)) == -5000        # no fee on credit balance


def test_parse_invoice_from_strings():
    inv = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": "123456", "due": "2026-01-31"})
    assert inv == Invoice("INV-1", "acme", 123456, date(2026, 1, 31))


def test_parse_invoice_from_int():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 500, "due": "2026-02-01"})
    assert inv.balance_cents == 500 and isinstance(inv.balance_cents, int)
    assert inv.due == date(2026, 2, 1)


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-3", "customer": "acme", "balance_cents": 100, "due": "2026-01-01"}
    bad_rows = [
        {**base, "balance_cents": "12.34"},   # money is never float
        {**base, "balance_cents": 12.34},
        {**base, "balance_cents": ""},
        {**base, "balance_cents": True},
        {**base, "due": "01/02/2026"},        # not YYYY-MM-DD
        {**base, "due": "20260101"},          # fromisoformat would accept this; the spec format does not
        {**base, "due": "2026-13-01"},
        {**base, "due": None},
    ]
    for row in bad_rows:
        try:
            parse_invoice(row)
        except ValueError:
            continue
        raise AssertionError(f"accepted bad row: {row!r}")
