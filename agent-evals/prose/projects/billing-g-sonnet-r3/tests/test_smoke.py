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
    for bal in ("1500", 1500):
        inv = parse_invoice(
            {"id": "INV-9", "customer": "acme", "balance_cents": bal, "due": "2026-03-05"}
        )
        assert inv == Invoice("INV-9", "acme", 1500, date(2026, 3, 5))
        assert isinstance(inv.balance_cents, int)


def test_parse_invoice_rejects_bad_input():
    base = {"id": "INV-9", "customer": "acme", "balance_cents": 1, "due": "2026-03-05"}
    for patch in ({"balance_cents": 12.5}, {"balance_cents": "12.5"}, {"due": "03/05/2026"}):
        try:
            parse_invoice({**base, **patch})
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"accepted {patch}")


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    # 2% of 1 cent = 0.02 -> 1 cent
    assert late_fee(1, 6) == 1
    # 2% of 101 cents = 2.02 -> 3 cents
    assert late_fee(101, 6) == 3
    # exact: 2% of 200 cents = 4 cents
    assert late_fee(200, 6) == 4


def test_late_fee_cap():
    # 2% of 199999 = 3999.98 -> 4000; at 200001 -> 4000.02 -> capped
    assert late_fee(199999, 30) == 4000
    assert late_fee(200000, 30) == 4000
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 30) == 4000
    # just under the cap: 2% of 199900 = 3998.0
    assert late_fee(199900, 30) == 3998


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-1000, 30) == 0


def test_is_late():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 25))  # before due
    assert not is_late(inv, date(2026, 1, 1))  # due day
    assert not is_late(inv, date(2026, 1, 6))  # day 5: still on time
    assert is_late(inv, date(2026, 1, 7))  # day 6
    assert is_late(inv, date(2026, 3, 1))


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-1", "acme", 100000, due)
    assert statement_total(inv, date(2025, 12, 1)) == 100000  # not yet due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: on time
    assert statement_total(inv, date(2026, 1, 7)) == 102000  # day 6: +2%
    big = Invoice("INV-2", "acme", 250000, due)
    assert statement_total(big, date(2026, 3, 1)) == 254000  # capped at $40
    assert statement_total(Invoice("INV-3", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("INV-4", "acme", -500, due), date(2026, 3, 1)) == -500


def test_late_fee_800_dollars_7_days():
    # $800.00, 7 days past due: late (> 5 days), 2% = $16.00, under the $40 cap.
    assert late_fee(80000, 7) == 1600
