from datetime import date

from billing import Invoice
from billing import is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_from_string_and_int_balance():
    a = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": "123456", "due": "2026-01-01"})
    b = parse_invoice({"id": "INV-1", "customer": "acme", "balance_cents": 123456, "due": "2026-01-01"})
    expected = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert a == expected
    assert b == expected


def _raises(exc, fn):
    try:
        fn()
    except exc:
        return True
    return False


def test_parse_invoice_rejects_bad_input():
    # Money must be integer cents; dates must be ISO.
    assert _raises(ValueError, lambda: parse_invoice(
        {"id": "x", "customer": "acme", "balance_cents": "12.50", "due": "2026-01-01"}))
    assert _raises(ValueError, lambda: parse_invoice(
        {"id": "x", "customer": "acme", "balance_cents": "100", "due": "01/02/2026"}))


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# Expected values follow the current terms (TERMS_VERSION 1.3):
# GRACE_DAYS 5, fee 2% (2/100), CAP_CENTS 4000.


def test_late_fee_grace_boundary():
    # Grace is 5 days: exactly 5 days past due is not late.
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 4) == 0
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, -5) == 0
    # 6 days past due is late: 2% of 10000 cents = 200 cents.
    assert late_fee(10000, 6) == 200


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 6) == 1        # 0.02 -> 1
    assert late_fee(50, 6) == 1       # 1.00 exact
    assert late_fee(51, 6) == 2       # 1.02 -> 2
    assert late_fee(333, 6) == 7      # 6.66 -> 7
    assert late_fee(1000, 6) == 20    # exact, no rounding


def test_late_fee_cap():
    assert late_fee(200000, 6) == 4000  # exactly at cap
    assert late_fee(200001, 6) == 4000  # 4000.02 -> 4001, capped
    assert late_fee(1_000_000, 30) == 4000


def test_late_fee_no_fee_on_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_late_fee_80000_day_7():
    # 7 days past due is late under v1.3 (grace 5); 2% of 80000 = 1600, under the 4000 cap.
    assert late_fee(80000, 7) == 1600


def test_is_late_grace_boundary():
    inv = Invoice("INV-1", "acme", 10000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 6)) is False  # 5 days past due: within grace
    assert is_late(inv, date(2026, 1, 7)) is True   # 6 days past due: late


def test_is_late_before_due():
    inv = Invoice("INV-1", "acme", 10000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 1)) is False


def test_statement_total():
    inv = Invoice("INV-1", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 10000  # before due: no fee
    assert statement_total(inv, date(2026, 1, 6)) == 10000   # 5 days: within grace
    assert statement_total(inv, date(2026, 1, 7)) == 10200   # 6 days: 2% fee = 200
    big = Invoice("INV-2", "acme", 1_000_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 1, 31)) == 1_004_000  # fee capped at 4000
