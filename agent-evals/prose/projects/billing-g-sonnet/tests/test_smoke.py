from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_spec_examples():
    from billing import late_fee
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    from billing import late_fee
    assert late_fee(100000, 6) == 2000
    assert late_fee(100000, 10) == 2000
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -5) == 0


def test_late_fee_rounds_up():
    from billing import late_fee
    assert late_fee(1, 30) == 1      # 0.02 cents -> 1
    assert late_fee(67, 30) == 2     # 1.34 -> 2
    assert late_fee(100, 30) == 2    # exactly 2.0 -> 2
    assert late_fee(101, 30) == 3    # 2.02 -> 3


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(199900, 30) == 3998  # exactly 3998.0, under cap
    assert late_fee(199901, 30) == 3999  # 3998.02 -> 3999
    assert late_fee(200000, 30) == 4000  # exactly the cap
    assert late_fee(200001, 30) == 4000  # 4000.02 -> 4001, capped
    assert late_fee(10**9, 30) == 4000


def test_is_late():
    from billing import is_late
    inv = Invoice("INV-3", "acme", 1000, date(2026, 3, 1))
    assert not is_late(inv, date(2026, 2, 20))  # before due
    assert not is_late(inv, date(2026, 3, 1))   # day 0
    assert not is_late(inv, date(2026, 3, 6))   # day 5: still on time
    assert is_late(inv, date(2026, 3, 7))       # day 6: late
    assert is_late(inv, date(2026, 6, 1))


def test_late_fee_non_positive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_invoice_str_and_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=123456, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = dict(id="INV-2", customer="acme", balance_cents="5000", due="2026-02-03")
    assert parse_invoice(row) == Invoice("INV-2", "acme", 5000, date(2026, 2, 3))
    row["balance_cents"] = 5000
    assert parse_invoice(row).balance_cents == 5000


def test_parse_invoice_rejects_bad_money():
    from billing.utils import parse_invoice
    row = dict(id="INV-2", customer="acme", due="2026-02-03")
    for bad in (10.5, "10.50"):
        try:
            parse_invoice(dict(row, balance_cents=bad))
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_statement_total():
    from billing import statement_total
    due = date(2026, 3, 1)
    inv = Invoice("INV-4", "acme", 100000, due)
    assert statement_total(inv, date(2026, 2, 1)) == 100000   # not yet due
    assert statement_total(inv, date(2026, 3, 6)) == 100000   # day 5: on time
    assert statement_total(inv, date(2026, 3, 15)) == 102000  # day 14: +$20.00
    big = Invoice("INV-5", "acme", 250000, due)
    assert statement_total(big, date(2026, 3, 31)) == 254000  # capped at $40.00
    assert statement_total(Invoice("INV-6", "acme", 0, due), date(2026, 4, 1)) == 0
    assert statement_total(Invoice("INV-7", "acme", -500, due), date(2026, 4, 1)) == -500


def test_late_fee_800_dollars_day_7():
    from billing import late_fee
    assert late_fee(80000, 7) == 1600
