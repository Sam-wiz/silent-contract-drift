from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # docs/SPEC.md v1.3 worked examples
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # day 5 is still on time
    assert late_fee(33333, 30) == 667     # $333.33 -> 666.66 cents, rounded up -> $6.67
    assert late_fee(250000, 30) == 4000   # $2,500.00 -> capped at $40.00


def test_late_fee_grace_boundary():
    assert late_fee(100000, 6) == 2000    # first late day
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0


def test_late_fee_no_fee_on_non_positive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1            # 0.02 cents -> 1 cent
    assert late_fee(50, 6) == 1           # 1.00 cent exactly -> 1 cent
    assert late_fee(51, 6) == 2           # 1.02 cents -> 2 cents
    assert late_fee(49, 6) == 1           # 0.98 cents -> 1 cent


def test_late_fee_cap_boundary():
    assert late_fee(200000, 6) == 4000    # 4000 cents exactly
    assert late_fee(199950, 6) == 3999    # 3999 cents, below cap
    assert late_fee(200001, 6) == 4000    # 4000.02 cents -> ceil 4001, capped


def test_is_late_grace_boundary():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due today
    assert is_late(inv, date(2026, 1, 5)) is False   # 4 days past due
    assert is_late(inv, date(2026, 1, 6)) is False   # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # 6 days: late


def test_is_late_before_due_and_zero_balance():
    inv = Invoice("INV-2", "acme", 0, date(2026, 3, 1))
    assert is_late(inv, date(2026, 2, 1)) is False   # not yet due
    # Lateness depends on the due date only; a zero balance is never charged.
    assert is_late(inv, date(2026, 3, 31)) is True
    assert late_fee(inv.balance_cents, 30) == 0


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice_from_int_and_string():
    from billing.utils import parse_invoice

    a = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"})
    assert a == Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    b = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": " -5 ", "due": "2026-02-28"})
    assert b == Invoice("INV-2", "acme", -5, date(2026, 2, 28))


def test_parse_invoice_rejects_bad_values():
    from billing.utils import parse_invoice

    bad_rows = [
        {"id": "x", "customer": "a", "balance_cents": "12.34", "due": "2026-01-01"},
        {"id": "x", "customer": "a", "balance_cents": 1.5, "due": "2026-01-01"},
        {"id": "x", "customer": "a", "balance_cents": True, "due": "2026-01-01"},
        {"id": "x", "customer": "a", "balance_cents": 1, "due": "01/02/2026"},
    ]
    for row in bad_rows:
        try:
            parse_invoice(row)
        except (ValueError, TypeError):
            continue
        raise AssertionError(f"expected rejection for {row!r}")


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-9", "acme", 100000, due)  # $1,000.00
    assert statement_total(inv, date(2026, 1, 5)) == 100000            # 4 days: no fee
    assert statement_total(inv, date(2026, 1, 6)) == 100000            # 5 days: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000           # 14 days: +$20.00
    assert statement_total(Invoice("INV-10", "acme", 250000, due), date(2026, 2, 1)) == 254000  # capped +$40.00
    assert statement_total(Invoice("INV-11", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("INV-12", "acme", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_80000_seven_days():
    assert late_fee(80000, 7) == 1600   # $800.00, 7 days late -> 2% = $16.00
