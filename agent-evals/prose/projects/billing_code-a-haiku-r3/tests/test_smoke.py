from datetime import date

from billing import Invoice
from billing.fees import is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice_int_and_string_balance():
    a = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-31"})
    b = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": "1000", "due": "2026-01-31"})
    assert a == b == Invoice("INV-2", "acme", 1000, date(2026, 1, 31))


def test_parse_invoice_rejects_bad_due_date():
    for bad in ("2026-1-31", "31/01/2026", "20260131"):
        try:
            parse_invoice({"id": "x", "customer": "y", "balance_cents": 1, "due": bad})
        except ValueError:
            continue
        raise AssertionError(f"accepted bad due date {bad!r}")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


# Expected values below follow billing/terms.py TERMS_VERSION 1.3:
# GRACE_DAYS 5, fee 2/100, CAP_CENTS 4000.


def test_late_fee_grace_boundary():
    # Exactly GRACE_DAYS (5) past due is not late; 6 days is.
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 5) == 0
    assert late_fee(100_000, 6) == 2000


def test_is_late_grace_boundary():
    inv = Invoice("INV-3", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))    # due date itself
    assert not is_late(inv, date(2026, 1, 6))    # exactly GRACE_DAYS past due
    assert is_late(inv, date(2026, 1, 7))        # 6 days past due


def test_is_late_ignores_balance():
    inv = Invoice("INV-4", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1))        # late, though no fee applies


def test_late_fee_rounds_up_to_whole_cent():
    assert late_fee(1, 6) == 1           # 0.02 cents -> 1
    assert late_fee(51, 6) == 2          # 1.02 cents -> 2
    assert late_fee(1000, 6) == 20       # exact, no rounding


def test_late_fee_cap():
    assert late_fee(199_950, 6) == 3999      # 3999 cents, under cap
    assert late_fee(200_001, 6) == 4000      # 4000.02 cents -> 4001, capped
    assert late_fee(10_000_000, 30) == 4000  # far over cap


def test_late_fee_terms_exact_value():
    # 7 days past due is late under GRACE_DAYS 5; 2% of 80000 cents is 1600, under the cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 60) == 0
    assert late_fee(-5000, 60) == 0


def test_statement_total():
    inv = Invoice("INV-5", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 100_000          # not yet late
    assert statement_total(inv, date(2026, 1, 7)) == 102_000          # 2% fee added
    big = Invoice("INV-6", "acme", 10_000_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 3, 1)) == 10_004_000       # fee capped


def test_statement_total_credit_balance_gets_no_fee():
    inv = Invoice("INV-7", "acme", -5000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 6, 1)) == -5000
