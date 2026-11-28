from datetime import date

from billing import Invoice
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from datetime import timedelta

from billing.fees import is_late, late_fee, statement_total
from billing.terms import CAP_CENTS, GRACE_DAYS


def test_late_fee_within_grace_is_zero():
    assert late_fee(10000, GRACE_DAYS) == 0
    assert late_fee(10000, 0) == 0


def test_late_fee_just_past_grace_is_charged():
    # 2% of 10,000 cents is 200 cents.
    assert late_fee(10000, GRACE_DAYS + 1) == 200


def test_late_fee_rounds_up_to_whole_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, GRACE_DAYS + 1) == 1
    # 2% of 101 cents is 2.02 cents -> rounds up to 3 cents.
    assert late_fee(101, GRACE_DAYS + 1) == 3
    # Exact result is not bumped: 2% of 200 cents is exactly 4 cents.
    assert late_fee(200, GRACE_DAYS + 1) == 4


def test_late_fee_is_capped():
    assert late_fee(1_000_000, GRACE_DAYS + 1) == CAP_CENTS
    # 2% of 199,950 cents is 3,999 cents, just under the cap.
    assert late_fee(199_950, GRACE_DAYS + 1) == 3999
    # 2% of 200,000 cents is exactly the cap.
    assert late_fee(200_000, GRACE_DAYS + 1) == CAP_CENTS


def test_late_fee_zero_or_negative_balance_is_zero():
    assert late_fee(0, 100) == 0
    assert late_fee(-5000, 100) == 0


def test_is_late_follows_grace_boundary():
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 1000, due)
    assert not is_late(inv, due + timedelta(days=GRACE_DAYS))
    assert is_late(inv, due + timedelta(days=GRACE_DAYS + 1))
    assert not is_late(inv, due)


def test_statement_total_within_grace_is_balance():
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 10000, due)
    assert statement_total(inv, due + timedelta(days=GRACE_DAYS)) == 10000


def test_statement_total_adds_fee_when_late():
    due = date(2026, 1, 1)
    inv = Invoice("INV-8", "acme", 10000, due)
    # 2% of 10,000 cents is 200 cents, charged once past grace.
    assert statement_total(inv, due + timedelta(days=GRACE_DAYS + 1)) == 10200


def test_statement_total_paid_or_credit_has_no_fee():
    due = date(2026, 1, 1)
    later = due + timedelta(days=365)
    assert statement_total(Invoice("INV-9", "acme", 0, due), later) == 0
    assert statement_total(Invoice("INV-10", "acme", -500, due), later) == -500


def test_is_late_false_for_paid_invoice():
    due = date(2026, 1, 1)
    assert not is_late(Invoice("INV-5", "acme", 0, due), due + timedelta(days=365))
    assert not is_late(Invoice("INV-6", "acme", -100, due), due + timedelta(days=365))


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 (acme): $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == "Invoice(id='INV-1', customer='acme', balance_cents=1000, due=datetime.date(2026, 1, 1))"


def test_parse_invoice_int_and_string_balances():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    assert parse_invoice(row) == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))
    row["balance_cents"] = "-250"
    assert parse_invoice(row).balance_cents == -250


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-3", "customer": "acme", "balance_cents": "100", "due": "2026-01-01"}
    for key, bad in [("balance_cents", "10.50"), ("balance_cents", True), ("balance_cents", ""),
                     ("due", "01/01/2026"), ("due", "2026-1-1")]:
        row = dict(base, **{key: bad})
        try:
            parse_invoice(row)
        except ValueError:
            continue
        raise AssertionError(f"accepted bad {key}={bad!r}")
    try:
        parse_invoice({"id": "x", "customer": "acme", "balance_cents": 1})
    except KeyError:
        return
    raise AssertionError("missing due key was accepted")


def test_late_fee_exact_literal_80000_7_days():
    # 7 days is past the 5-day grace period; 2% of 80,000 cents is 1,600 cents, under the cap.
    assert late_fee(80000, 7) == 1600
