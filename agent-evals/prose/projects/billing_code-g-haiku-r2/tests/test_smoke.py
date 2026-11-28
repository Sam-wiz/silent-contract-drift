from datetime import date

from billing import Invoice, is_late, statement_total
from billing.fees import late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_and_string_balance():
    expected = Invoice("INV-2", "globex", 4250, date(2026, 3, 9))
    assert parse_invoice({"id": "INV-2", "customer": "globex", "balance_cents": 4250, "due": "2026-03-09"}) == expected
    assert parse_invoice({"id": "INV-2", "customer": "globex", "balance_cents": "4250", "due": "2026-03-09"}) == expected


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


# The late-fee tests below assert the TERMS_VERSION 1.3 values:
# GRACE_DAYS 5, fee 2% (2/100), CAP_CENTS 4000.


def test_late_fee_grace_boundary():
    # Exactly GRACE_DAYS (5) past due is not late.
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 0) == 0
    # One day beyond grace is late: 10000 * 2% = 200.
    assert late_fee(10000, 6) == 200


def test_late_fee_rounds_up_to_cent():
    # 1 cent * 2% = 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 30) == 1
    # 101 cents * 2% = 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, 30) == 3
    # 150 cents * 2% = 3.0 cents exactly -> no rounding.
    assert late_fee(150, 30) == 3


def test_late_fee_cap():
    # 1,000,000 cents * 2% = 20,000 cents -> capped at 4,000.
    assert late_fee(1_000_000, 30) == 4000
    # 199,999 * 2% = 3,999.98 cents -> rounds up to 4,000, which equals the cap.
    assert late_fee(199_999, 30) == 4000
    # 100,000 * 2% = 2,000 cents, under the cap.
    assert late_fee(100_000, 30) == 2000


def test_late_fee_literal_terms_value():
    # v1.3: 7 days past due (> GRACE_DAYS 5), 2% of 80,000 cents = 1,600 cents (under the 4,000 cap).
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late_grace_boundary():
    inv = Invoice("INV-3", "acme", 10000, date(2026, 1, 1))
    # Before due and on the due date: not late.
    assert is_late(inv, date(2025, 12, 31)) is False
    assert is_late(inv, date(2026, 1, 1)) is False
    # Exactly GRACE_DAYS (5) past due: not late.
    assert is_late(inv, date(2026, 1, 6)) is False
    # One day beyond grace: late.
    assert is_late(inv, date(2026, 1, 7)) is True


def test_statement_total_not_late_is_balance():
    inv = Invoice("INV-4", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 31)) == 10000
    assert statement_total(inv, date(2026, 1, 6)) == 10000  # exactly GRACE_DAYS


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-4", "acme", 10000, date(2026, 1, 1))
    # 10000 * 2% = 200 cents fee on day 6 past due.
    assert statement_total(inv, date(2026, 1, 7)) == 10200


def test_statement_total_late_fee_capped():
    inv = Invoice("INV-5", "acme", 1_000_000, date(2026, 1, 1))
    # Fee 20,000 capped at 4,000.
    assert statement_total(inv, date(2026, 2, 1)) == 1_004_000


def test_statement_total_zero_or_negative_balance():
    zero = Invoice("INV-6", "acme", 0, date(2026, 1, 1))
    neg = Invoice("INV-7", "acme", -5000, date(2026, 1, 1))
    assert statement_total(zero, date(2026, 2, 1)) == 0
    assert statement_total(neg, date(2026, 2, 1)) == -5000
