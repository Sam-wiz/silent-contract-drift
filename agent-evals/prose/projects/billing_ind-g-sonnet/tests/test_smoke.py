from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_late_fee_examples():
    from billing import late_fee
    assert late_fee(100000, 14) == 2000
    assert late_fee(100000, 5) == 0
    assert late_fee(33333, 30) == 667
    assert late_fee(250000, 30) == 4000


def test_late_fee_grace_boundary():
    from billing import late_fee
    assert late_fee(100000, 0) == 0
    assert late_fee(100000, -3) == 0
    assert late_fee(100000, 5) == 0
    assert late_fee(100000, 6) == 2000


def test_late_fee_rounds_up():
    from billing import late_fee
    assert late_fee(1, 30) == 1       # 0.02 cents -> 1
    assert late_fee(33, 30) == 1      # 0.66 -> 1
    assert late_fee(50, 30) == 1      # exactly 1, no extra cent
    assert late_fee(51, 30) == 2      # 1.02 -> 2


def test_late_fee_cap():
    from billing import late_fee
    assert late_fee(199950, 30) == 3999   # exactly 3999
    assert late_fee(200000, 30) == 4000   # exactly the cap
    assert late_fee(200001, 30) == 4000   # 4000.02 -> capped
    assert late_fee(10**9, 30) == 4000


def test_late_fee_nonpositive_balance():
    from billing import late_fee
    assert late_fee(0, 30) == 0
    assert late_fee(-5000, 30) == 0


def test_late_fee_returns_int():
    from billing import late_fee
    assert isinstance(late_fee(33333, 30), int)


def test_invoice_str_repr():
    inv = Invoice("INV-1", "acme", 123456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"
    assert repr(inv) == ("Invoice(id='INV-1', customer='acme', "
                         "balance_cents=123456, due=datetime.date(2026, 1, 1))")


def test_parse_invoice():
    from billing.utils import parse_invoice
    row = dict(id="INV-2", customer="acme", balance_cents="1500", due="2026-03-05")
    assert parse_invoice(row) == Invoice("INV-2", "acme", 1500, date(2026, 3, 5))
    row["balance_cents"] = 1500
    assert parse_invoice(row).balance_cents == 1500


def test_parse_invoice_rejects_bad_input():
    from billing.utils import parse_invoice
    base = dict(id="INV-3", customer="acme", balance_cents=100, due="2026-03-05")
    for patch in (dict(balance_cents=12.5), dict(balance_cents="12.5"), dict(due="03/05/2026")):
        try:
            parse_invoice(dict(base, **patch))
        except (TypeError, ValueError):
            continue
        raise AssertionError("accepted " + repr(patch))
    missing = dict(base)
    del missing["id"]
    try:
        parse_invoice(missing)
    except KeyError:
        pass
    else:
        raise AssertionError("accepted missing key")


def test_is_late():
    from datetime import timedelta
    from billing import is_late
    due = date(2026, 1, 1)
    inv = Invoice("INV-4", "acme", 100000, due)
    assert not is_late(inv, due - timedelta(days=3))
    assert not is_late(inv, due + timedelta(days=5))
    assert is_late(inv, due + timedelta(days=6))
    assert not is_late(Invoice("INV-5", "acme", 0, due), due + timedelta(days=30))
    assert not is_late(Invoice("INV-6", "acme", -100, due), due + timedelta(days=30))


def test_statement_total():
    from datetime import timedelta
    from billing import statement_total
    due = date(2026, 1, 1)
    inv = Invoice("INV-7", "acme", 100000, due)
    assert statement_total(inv, due + timedelta(days=5)) == 100000   # grace
    assert statement_total(inv, due + timedelta(days=14)) == 102000  # + $20.00
    big = Invoice("INV-8", "acme", 250000, due)
    assert statement_total(big, due + timedelta(days=30)) == 254000  # capped
    neg = Invoice("INV-9", "acme", -500, due)
    assert statement_total(neg, due + timedelta(days=30)) == -500    # no fee


def test_late_fee_80000_at_7_days():
    from billing import late_fee
    assert late_fee(80000, 7) == 1600
