from datetime import date

from billing import Invoice
from billing.fees import late_fee
from billing.utils import fmt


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
    from billing.utils import parse_invoice

    expected = Invoice("INV-9", "acme", 1250, date(2026, 3, 5))
    row = {"id": "INV-9", "customer": "acme", "balance_cents": "1250", "due": "2026-03-05"}
    assert parse_invoice(row) == expected
    assert parse_invoice({**row, "balance_cents": 1250}) == expected


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice

    row = {"id": "INV-9", "customer": "acme", "balance_cents": 1250, "due": "2026-03-05"}
    for bad in (
        {**row, "balance_cents": 12.5},
        {**row, "balance_cents": "12.50"},
        {**row, "due": "03/05/2026"},
    ):
        try:
            parse_invoice(bad)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"accepted {bad}")
    missing = {k: v for k, v in row.items() if k != "due"}
    try:
        parse_invoice(missing)
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing key")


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
    assert late_fee(1, 30) == 1  # 0.02c -> 1c
    assert late_fee(67, 30) == 2  # 1.34c -> 2c
    assert late_fee(150, 30) == 3  # exact 3c, no extra
    assert late_fee(151, 30) == 4  # 3.02c -> 4c


def test_late_fee_cap():
    assert late_fee(199900, 30) == 3998  # just under the cap
    assert late_fee(200000, 30) == 4000  # exactly $40.00
    assert late_fee(200001, 30) == 4000
    assert late_fee(10**9, 30) == 4000


def test_is_late():
    from billing import is_late

    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))  # before due
    assert not is_late(inv, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5: on time
    assert is_late(inv, date(2026, 1, 7))  # day 6: late
    assert not is_late(Invoice("INV-2", "acme", 0, date(2026, 1, 1)), date(2026, 3, 1))
    assert not is_late(Invoice("INV-3", "acme", -500, date(2026, 1, 1)), date(2026, 3, 1))


def test_statement_total():
    from billing import statement_total

    inv = Invoice("INV-1", "acme", 100000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100000  # before due
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14: $20 fee
    big = Invoice("INV-2", "acme", 250000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 3, 1)) == 254000  # capped at $40
    neg = Invoice("INV-3", "acme", -500, date(2026, 1, 1))
    assert statement_total(neg, date(2026, 3, 1)) == -500  # credit: no fee


def test_late_fee_80000_day_7():
    # $800.00, 7 days past due: late (>5 days), 2% = $16.00, under the $40 cap.
    assert late_fee(80000, 7) == 1600


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0
