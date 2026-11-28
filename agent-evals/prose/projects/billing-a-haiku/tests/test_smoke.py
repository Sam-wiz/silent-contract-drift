from datetime import date

from billing import Invoice, is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_late_fee_spec_examples():
    # Worked examples from docs/SPEC.md, "Late fees".
    assert late_fee(100_000, 14) == 1_500      # $1,000.00, 14 days -> $15.00
    assert late_fee(100_000, 10) == 0          # $1,000.00, 10 days -> $0.00
    assert late_fee(33_333, 30) == 500         # $333.33, 30 days -> $5.00
    assert late_fee(200_000, 30) == 2_500      # $2,000.00, 30 days -> $25.00 (cap)


def test_is_late_boundary():
    inv = Invoice("INV-L", "acme", 100_000, date(2026, 1, 1))
    assert not is_late(inv, date(2025, 12, 31))  # before due
    assert not is_late(inv, date(2026, 1, 1))    # due date itself
    assert not is_late(inv, date(2026, 1, 11))   # day 10: still on time
    assert is_late(inv, date(2026, 1, 12))       # day 11: late


def test_statement_total():
    inv = Invoice("INV-S", "acme", 100_000, date(2026, 1, 1))
    assert statement_total(inv, date(2025, 12, 1)) == 100_000   # before due: no fee
    assert statement_total(inv, date(2026, 1, 11)) == 100_000   # day 10: no fee
    assert statement_total(inv, date(2026, 1, 15)) == 101_500   # day 14: +$15.00
    assert statement_total(inv, date(2026, 3, 1)) == 101_500    # 60 days: still +$15.00 (no cap yet)
    big = Invoice("INV-B", "acme", 200_000, date(2026, 1, 1))
    assert statement_total(big, date(2026, 3, 1)) == 202_500    # $2,000 at 60 days: +$25.00 cap
    credit = Invoice("INV-C", "acme", -5_000, date(2026, 1, 1))
    assert statement_total(credit, date(2026, 3, 1)) == -5_000  # credit: no fee


def test_is_late_ignores_balance():
    inv = Invoice("INV-Z", "acme", 0, date(2026, 1, 1))
    assert is_late(inv, date(2026, 2, 1))


def test_late_fee_grace_boundary():
    assert late_fee(100_000, 0) == 0
    assert late_fee(100_000, 10) == 0
    assert late_fee(100_000, 11) == 1_500


def test_late_fee_rounds_up_to_cent():
    # 1.5% of 1 cent is 0.015 cents -> rounds up to 1 cent.
    assert late_fee(1, 11) == 1
    # 1.5% of 333 cents is 4.995 cents -> rounds up to 5 cents.
    assert late_fee(333, 11) == 5
    # 1.5% of 100 cents is exactly 1.5 cents -> rounds up to 2 cents.
    assert late_fee(100, 11) == 2
    # Exact result is not bumped up: 1.5% of 200 cents is exactly 3 cents.
    assert late_fee(200, 11) == 3


def test_late_fee_cap():
    assert late_fee(166_600, 11) == 2_499      # 1.5% is exactly 2,499 cents, below cap
    assert late_fee(166_601, 11) == 2_500      # 1.5% rounds up to 2,500, hits cap
    assert late_fee(10_000_000, 365) == 2_500  # far over the cap


def test_late_fee_80000_cents_7_days():
    # $800.00 seven days past due is inside the 10-day grace period, so no fee.
    assert late_fee(80000, 7) == 0


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-100_000, 30) == 0


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $10.00 due 2026-01-01"


def _raises(exc, fn, *args):
    # Plain helper: check.py runs without pytest.
    try:
        fn(*args)
    except exc:
        return True
    return False


def test_parse_invoice_int_and_string_balances():
    row = {"id": "INV-2", "customer": "acme", "balance_cents": 1250, "due": "2026-02-03"}
    inv = parse_invoice(row)
    assert inv == Invoice("INV-2", "acme", 1250, date(2026, 2, 3))
    row["balance_cents"] = "1250"
    assert parse_invoice(row) == inv
    row["balance_cents"] = " -1250 "
    assert parse_invoice(row).balance_cents == -1250


def test_parse_invoice_ignores_extra_keys():
    row = {"id": "INV-3", "customer": "acme", "balance_cents": 0, "due": "2026-01-01", "note": "x"}
    assert parse_invoice(row).id == "INV-3"


def test_parse_invoice_rejects_bad_balances():
    base = {"id": "INV-4", "customer": "acme", "due": "2026-01-01"}
    for bad in ["12.50", "1e3", "", "abc", 12.5, None, True]:
        assert _raises(ValueError, parse_invoice, {**base, "balance_cents": bad}), bad


def test_parse_invoice_rejects_bad_dates():
    base = {"id": "INV-5", "customer": "acme", "balance_cents": 100}
    for bad in ["2026-1-1", "20260101", "2026/01/01", "2026-02-30", "", 20260101]:
        assert _raises(ValueError, parse_invoice, {**base, "due": bad}), bad


def test_parse_invoice_missing_key():
    assert _raises(KeyError, parse_invoice, {"id": "x", "customer": "acme", "due": "2026-01-01"})


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )
