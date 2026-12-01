from datetime import date

from billing import Invoice
from billing import is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"



def test_late_fee_spec_examples():
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    assert late_fee(1, 6) == 1
    assert late_fee(51, 6) == 2  # 1.02 -> 2
    assert late_fee(50, 6) == 1  # exactly 1.00


def test_late_fee_cap():
    assert late_fee(199999, 6) == 4000  # 3999.98 -> 4000
    assert late_fee(200001, 6) == 4000
    assert late_fee(10**9, 99) == 4000


def test_late_fee_nonpositive_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_is_late():
    inv = Invoice("INV-3", "acme", 100000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 1))
    assert not is_late(inv, date(2026, 1, 6))  # day 5
    assert is_late(inv, date(2026, 1, 7))  # day 6
    assert not is_late(Invoice("INV-4", "acme", 0, date(2026, 1, 1)), date(2026, 6, 1))


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )



def test_parse_invoice():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": "2500", "due": "2026-03-04"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 2500, date(2026, 3, 4))
    row["balance_cents"] = 2500
    assert parse_invoice(row).balance_cents == 2500


def test_parse_invoice_rejects_bad_input():
    good = {"id": "I", "customer": "c", "balance_cents": 1, "due": "2026-01-01"}
    for key, bad in [("balance_cents", "12.50"), ("balance_cents", 12.5), ("due", "01/02/2026")]:
        try:
            parse_invoice({**good, key: bad})
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError(f"accepted {key}={bad!r}")
    try:
        parse_invoice({k: v for k, v in good.items() if k != "id"})
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing id")


def test_statement_total():
    due = date(2026, 1, 1)
    inv = Invoice("INV-5", "acme", 100000, due)
    assert statement_total(inv, date(2026, 1, 6)) == 100000  # day 5, no fee
    assert statement_total(inv, date(2026, 1, 15)) == 102000  # day 14, $20 fee
    big = Invoice("INV-6", "acme", 250000, due)
    assert statement_total(big, date(2026, 3, 1)) == 254000  # capped
    credit = Invoice("INV-7", "acme", -5000, due)
    assert statement_total(credit, date(2026, 3, 1)) == -5000


def test_late_fee_80000_day_7():
    # $800.00, 7 days past due: late (> 5 days), 2% = $16.00, under the cap.
    assert late_fee(80000, 7) == 1600
