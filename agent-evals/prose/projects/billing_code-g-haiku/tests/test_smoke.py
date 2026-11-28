from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


from billing import is_late, late_fee, statement_total
from billing import terms

# These literal expectations encode terms v1.3 (GRACE_DAYS=5, 2%, CAP_CENTS=4000).
# If the billing team changes terms, update these deliberately.


def test_terms_v13_values():
    assert terms.TERMS_VERSION == "1.3"
    assert (terms.GRACE_DAYS, terms.FEE_RATE_NUM, terms.FEE_RATE_DEN, terms.CAP_CENTS) == (5, 2, 100, 4000)


def test_late_fee_grace_boundary():
    # Exactly GRACE_DAYS (5) past due is not late; one more day is.
    assert late_fee(10000, 5) == 0
    assert late_fee(10000, 6) == 200


def test_late_fee_not_late_before_due():
    assert late_fee(10000, 0) == 0
    assert late_fee(10000, -5) == 0


def test_late_fee_rate():
    assert late_fee(10000, 30) == 200  # 2% of $100.00


def test_late_fee_rounds_up_to_cent():
    assert late_fee(1, 30) == 1        # 0.02 cents -> 1
    assert late_fee(100, 30) == 2      # 2.0 cents exact -> 2
    assert late_fee(333, 30) == 7      # 6.66 cents -> 7
    assert late_fee(200, 30) == 4      # 4.0 cents exact -> 4


def test_late_fee_cap():
    assert late_fee(199999, 30) == 4000  # 3999.98 -> 4000, at cap
    assert late_fee(200000, 30) == 4000  # exactly 4000
    assert late_fee(200001, 30) == 4000  # 4000.02 -> 4001 -> capped
    assert late_fee(1_000_000, 30) == terms.CAP_CENTS


def test_is_late_grace_boundary():
    inv = Invoice("INV-5", "acme", 10000, date(2026, 1, 1))
    assert is_late(inv, date(2026, 1, 6)) is False  # 5 days past due, within grace
    assert is_late(inv, date(2026, 1, 7)) is True   # 6 days past due


def test_is_late_before_due_and_zero_balance():
    inv = Invoice("INV-6", "acme", 10000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False
    # Lateness is decided by dates alone; a zero balance still counts as late.
    paid = Invoice("INV-7", "acme", 0, date(2026, 1, 1))
    assert is_late(paid, date(2026, 1, 7)) is True


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "INV-1 acme $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == "Invoice(id='INV-1', customer='acme', balance_cents=1000, due=datetime.date(2026, 1, 1))"


from billing.utils import parse_invoice


def test_parse_invoice_int_balance():
    inv = parse_invoice({"id": "INV-2", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"})
    assert inv == Invoice("INV-2", "acme", 1000, date(2026, 1, 1))


def test_parse_invoice_string_balance():
    inv = parse_invoice({"id": "INV-3", "customer": "acme", "balance_cents": "-250", "due": "2026-02-28"})
    assert inv.balance_cents == -250
    assert inv.due == date(2026, 2, 28)


def _raises(exc_type, fn):
    try:
        fn()
    except exc_type:
        return True
    return False


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-4", "customer": "acme", "balance_cents": 1000, "due": "2026-01-01"}
    assert _raises(ValueError, lambda: parse_invoice({**base, "balance_cents": "10.00"}))
    assert _raises(TypeError, lambda: parse_invoice({**base, "balance_cents": 10.5}))
    assert _raises(TypeError, lambda: parse_invoice({**base, "balance_cents": True}))
    assert _raises(ValueError, lambda: parse_invoice({**base, "due": "20260101"}))
    assert _raises(ValueError, lambda: parse_invoice({**base, "due": "2026-02-30"}))


def test_statement_total_not_late():
    inv = Invoice("INV-8", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 1)) == 10000
    assert statement_total(inv, date(2026, 1, 6)) == 10000  # 5 days, within grace


def test_statement_total_late_adds_fee():
    inv = Invoice("INV-9", "acme", 10000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 7)) == 10200  # 6 days, fee 200


def test_statement_total_capped_fee():
    inv = Invoice("INV-10", "acme", 200000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 2, 1)) == 204000  # fee capped at 4000


def test_statement_total_zero_and_credit_balances():
    paid = Invoice("INV-11", "acme", 0, date(2026, 1, 1))
    assert statement_total(paid, date(2026, 2, 1)) == 0
    credit = Invoice("INV-12", "acme", -500, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 2, 1)) == -500


def test_late_fee_80000_day_7():
    # Terms v1.3: 7 days is past the 5-day grace; 2% of 80000 is 1600, under the 4000 cap.
    assert late_fee(80000, 7) == 1600
