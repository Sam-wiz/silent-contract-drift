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


def test_parse_invoice():
    expected = Invoice("INV-2", "globex", 2500, date(2026, 3, 15))
    assert parse_invoice({"id": "INV-2", "customer": "globex",
                          "balance_cents": 2500, "due": "2026-03-15"}) == expected
    assert parse_invoice({"id": "INV-2", "customer": "globex",
                          "balance_cents": "2500", "due": "2026-03-15"}) == expected


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_grace_boundary():
    # v1.3 terms: late only when MORE than GRACE_DAYS (5) past due.
    assert late_fee(1000, 0) == 0
    assert late_fee(1000, 5) == 0
    assert late_fee(1000, 6) == 20


def test_late_fee_v1_3_known_value():
    # v1.3: 7 days past due is late; 2% of 80000 cents = 1600 cents (under the cap).
    assert late_fee(80000, 7) == 1600


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-500, 30) == 0


def test_late_fee_rounds_up_to_cent():
    # v1.3 terms: FEE_RATE is 2%.
    assert late_fee(1000, 30) == 20       # exact: 2% of 1000
    assert late_fee(1001, 30) == 21       # 20.02 -> 21
    assert late_fee(1, 30) == 1           # 0.02 -> 1


def test_late_fee_cap():
    # v1.3 terms: CAP_CENTS is 4000.
    # 199999 * 2% = 3999.98 -> 4000, exactly at the cap.
    assert late_fee(199999, 30) == 4000
    # 200001 * 2% = 4000.02 -> 4001, capped to 4000.
    assert late_fee(200001, 30) == 4000
    assert late_fee(10_000_000, 30) == 4000


def test_statement_total():
    inv = Invoice("INV-4", "acme", 1000, date(2026, 1, 1))
    assert statement_total(inv, date(2026, 1, 6)) == 1000   # 5 days: no fee
    assert statement_total(inv, date(2026, 1, 7)) == 1020   # 6 days: 2% fee
    assert statement_total(inv, date(2026, 1, 31)) == 1020  # fee does not grow
    # Cap applies to the fee; the balance is added in full.
    big = Invoice("INV-5", "acme", 1_000_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 2, 1)) == 1_004_000
    # Credit balance: no fee, total is the balance itself.
    credit = Invoice("INV-6", "acme", -500, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 2, 1)) == -500


def test_is_late_grace_boundary():
    inv = Invoice("INV-3", "acme", 1000, date(2026, 1, 1))
    assert is_late(inv, date(2025, 12, 31)) is False   # before due
    assert is_late(inv, date(2026, 1, 1)) is False     # due today
    assert is_late(inv, date(2026, 1, 6)) is False     # 5 days: within grace
    assert is_late(inv, date(2026, 1, 7)) is True      # 6 days: late
