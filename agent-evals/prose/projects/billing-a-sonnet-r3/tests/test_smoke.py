from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', "
        "balance_cents=123456, due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    for balance in (123456, "123456"):
        inv = parse_invoice(
            {"id": "INV-9", "customer": "acme", "balance_cents": balance, "due": "2026-03-05"}
        )
        assert inv == Invoice("INV-9", "acme", 123456, date(2026, 3, 5))
        assert isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-9", "customer": "acme", "balance_cents": 100, "due": "2026-03-05"}
    for override in ({"balance_cents": 12.5}, {"balance_cents": "12.5"}, {"due": "03/05/2026"}):
        try:
            parse_invoice({**base, **override})
        except ValueError:
            continue
        raise AssertionError(f"accepted {override}")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    # 2% of 101 cents = 2.02 -> 3
    assert late_fee(101, 6) == 3
    # 2% of 1 cent = 0.02 -> 1
    assert late_fee(1, 6) == 1
    # exact: 2% of 150 cents = 3
    assert late_fee(150, 6) == 3


def test_late_fee_cap():
    # 2% of 200000 = 4000 exactly (at cap)
    assert late_fee(200000, 30) == 4000
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 30) == 4000
    assert late_fee(199900, 30) == 3998


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    assert isinstance(late_fee(100000, 14), int)


def test_is_late():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due date
    assert not is_late(inv, date(2026, 1, 1))  # due day
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert is_late(inv, date(2026, 3, 1))


def test_is_late_agrees_with_late_fee():
    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    for days in range(-2, 40):
        as_of = date.fromordinal(inv.due.toordinal() + days)
        assert is_late(inv, as_of) == (late_fee(inv.balance_cents, days) > 0)


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 1)) == 100000  # not late
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: grace
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: +$20.00
    # rounded-up fee: $333.33 -> $6.67
    assert statement_total(Invoice("I", "c", 33333, due), date(2026, 1, 31)) == 34000
    # capped fee: $2,500.00 + $40.00
    assert statement_total(Invoice("I", "c", 250000, due), date(2026, 1, 31)) == 254000


def test_statement_total_nonpositive_balance():
    due = date(2026, 1, 1)
    assert statement_total(Invoice("I", "c", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("I", "c", -5000, due), date(2026, 3, 1)) == -5000


def test_late_fee_800_dollars_7_days():
    # SPEC v1.3: day 7 > 5-day grace, so late; 2% of $800.00 = $16.00, under the cap.
    assert late_fee(80000, 7) == 1600
