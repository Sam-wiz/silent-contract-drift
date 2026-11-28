from datetime import date

from billing import Invoice, late_fee
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice():
    invoice = parse_invoice({
        "id": "INV-2",
        "customer": "acme",
        "balance_cents": "1234",
        "due": "2026-02-03",
    })
    assert invoice == Invoice("INV-2", "acme", 1234, date(2026, 2, 3))

    integer_balance = parse_invoice({
        "id": "INV-3",
        "customer": "beta",
        "balance_cents": 0,
        "due": "2026-02-04",
    })
    assert integer_balance.balance_cents == 0


def test_late_fee_spec_examples():
    assert late_fee(100_000, 14) == 2_000
    assert late_fee(100_000, 5) == 0
    assert late_fee(33_333, 30) == 667
    assert late_fee(250_000, 30) == 4_000


def test_late_fee_threshold_and_nonpositive_balances():
    assert late_fee(1_000, 0) == 0
    assert late_fee(1_000, 5) == 0
    assert late_fee(1_000, 6) == 20
    assert late_fee(0, 30) == 0
    assert late_fee(-1_000, 30) == 0


def test_late_fee_rounds_up_to_a_cent():
    assert late_fee(1, 6) == 1
    assert late_fee(101, 6) == 3


def test_late_fee_on_80000_cents():
    assert late_fee(80000, 7) == 1600
