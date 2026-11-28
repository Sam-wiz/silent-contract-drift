from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == "Invoice(id='INV-1', customer='acme', balance_cents=1000, due=datetime.date(2026, 1, 1))"


def test_parse_invoice_int_and_str_balance():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    row["balance_cents"] = "-250"
    assert parse_invoice(row).balance_cents == -250


def test_parse_invoice_rejects_decimal_balance():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": "10.00", "due": "2026-01-01"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("decimal balance string was accepted")


def test_parse_invoice_rejects_bad_date():
    row = {"id": "INV-4", "customer": "acme", "balance_cents": 1000, "due": "01/02/2026"}
    try:
        parse_invoice(row)
    except ValueError:
        pass
    else:
        raise AssertionError("non-ISO due date was accepted")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100000, 14) == 2000   # $1,000.00, 14 days -> $20.00
    assert late_fee(100000, 5) == 0       # day 5 is still on time
    assert late_fee(33333, 30) == 667     # $333.33, 30 days -> $6.67 (666.66 rounds up)
    assert late_fee(250000, 30) == 4000   # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 6) == 1
    # 2% of 67 cents is 1.34 cents -> rounds up to 2 cents.
    assert late_fee(67, 6) == 2
    # Exact value: 2% of 50 cents is exactly 1 cent, no rounding needed.
    assert late_fee(50, 6) == 1


def test_late_fee_cap_boundary():
    # 2% of 199999 cents is 3999.98 -> rounds up to 4000, exactly the cap.
    assert late_fee(199999, 6) == 4000
    # 2% of 199900 cents is exactly 3998, just under the cap.
    assert late_fee(199900, 6) == 3998
    # Far above the cap stays at $40.00.
    assert late_fee(10**9, 365) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(33333, 30), int)


def test_late_fee_80000_7_days():
    # $800.00, 7 days past due: late (more than 5), 2% = 1600 cents, under the cap.
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_boundary():
    inv = Invoice("INV-5", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 1)) is False   # due today
    assert is_late(inv, date(2026, 1, 5)) is False   # 4 days past due
    assert is_late(inv, date(2026, 1, 6)) is False   # day 5 is still on time
    assert is_late(inv, date(2026, 1, 7)) is True    # day 6 is late


def test_is_late_before_due():
    inv = Invoice("INV-6", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 25)) is False


def test_is_late_crosses_month_boundary():
    inv = Invoice("INV-7", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1)) is True    # 31 days past due


def test_statement_total_on_time_is_balance():
    inv = Invoice("INV-8", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100000   # day 5, no fee


def test_statement_total_adds_late_fee():
    inv = Invoice("INV-9", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # 14 days -> $20.00 fee
    inv = Invoice("INV-10", "acme", 33333, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 33333 + 667  # 30 days -> $6.67 fee


def test_statement_total_caps_fee():
    inv = Invoice("INV-11", "acme", 250000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 31)) == 250000 + 4000  # $40.00 cap


def test_statement_total_nonpositive_balance_has_no_fee():
    inv = Invoice("INV-12", "acme", 0, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == 0
    inv = Invoice("INV-13", "acme", -500, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 3, 1)) == -500
