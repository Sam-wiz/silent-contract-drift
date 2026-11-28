from datetime import date

from billing import Invoice
from billing.fees import is_late, late_fee, statement_total
from billing.utils import fmt, parse_invoice


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_invoice_str():
    inv = Invoice("INV-1", "acme", 123_456, date(2026, 1, 1))
    assert str(inv) == "Invoice INV-1 for acme: $1,234.56 due 2026-01-01"


def test_invoice_repr():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert repr(inv) == (
        "Invoice(id='INV-1', customer='acme', balance_cents=1000, "
        "due=datetime.date(2026, 1, 1))"
    )


def test_fmt():
    assert fmt(123456) == "$1,234.56"


def test_parse_invoice_int_and_string_balance():
    expected = Invoice("INV-9", "acme", -1250, date(2026, 3, 4))
    assert parse_invoice({"id": "INV-9", "customer": "acme",
                          "balance_cents": -1250, "due": "2026-03-04"}) == expected
    assert parse_invoice({"id": "INV-9", "customer": "acme",
                          "balance_cents": "-1250", "due": "2026-03-04"}) == expected


def test_parse_invoice_rejects_bad_values():
    base = {"id": "INV-9", "customer": "acme", "balance_cents": "100", "due": "2026-03-04"}
    for key, bad in [("balance_cents", "12.50"), ("balance_cents", 12.5),
                     ("balance_cents", True), ("balance_cents", None),
                     ("due", "2026-3-4"), ("due", "20260304"), ("due", "2026-02-30"),
                     ("due", date(2026, 3, 4))]:
        row = dict(base, **{key: bad})
        try:
            parse_invoice(row)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {key}={bad!r}")


def test_parse_invoice_missing_key():
    try:
        parse_invoice({"id": "INV-9", "customer": "acme", "balance_cents": 1})
    except KeyError:
        return
    raise AssertionError("expected KeyError for missing due")


def test_late_fee_worked_examples():
    # Worked examples from docs/SPEC.md v1.3, "Late fees".
    assert late_fee(100_000, 14) == 2_000  # $1,000.00, 14 days -> $20.00
    assert late_fee(100_000, 5) == 0       # $1,000.00, 5 days -> $0.00
    assert late_fee(33_333, 30) == 667     # $333.33, 30 days -> $6.67
    assert late_fee(250_000, 30) == 4_000  # $2,500.00, 30 days -> $40.00 (cap)


def test_late_fee_grace_period():
    # On day 5 still on time; day 6 is late.
    assert late_fee(10_000, 5) == 0
    assert late_fee(10_000, 6) == 200
    assert late_fee(10_000, 0) == 0
    assert late_fee(10_000, -3) == 0


def test_late_fee_80000_7_days():
    # $800.00 at 2% is $16.00 = 1,600 cents; 7 days is past the 5-day grace
    # period and below the $40.00 cap.
    assert late_fee(80_000, 7) == 1_600


def test_late_fee_rounds_up_to_cent():
    # 2% of 1 cent is 0.02 cents -> rounds up to 1 cent.
    assert late_fee(1, 30) == 1
    # 2% of 51 cents is 1.02 cents -> rounds up to 2 cents.
    assert late_fee(51, 30) == 2
    # 2% of 50 cents is exactly 1 cent, no rounding needed.
    assert late_fee(50, 30) == 1
    # 2% of 100 cents is exactly 2 cents.
    assert late_fee(100, 30) == 2


def test_late_fee_cap():
    assert late_fee(199_999, 30) == 4_000  # 2% = 3,999.98 -> rounds up to 4,000
    assert late_fee(200_000, 30) == 4_000  # 2% = 4,000 exactly, at the cap
    assert late_fee(200_001, 30) == 4_000  # 2% = 4,000.02 -> capped at 4,000
    assert late_fee(10_000_000, 365) == 4_000


def test_late_fee_zero_or_negative_balance():
    assert late_fee(0, 30) == 0
    assert late_fee(-5_000, 30) == 0


def test_statement_total():
    due = date(2026, 1, 1)
    # $1,000.00, 14 days past due: $1,000.00 + $20.00 fee.
    assert statement_total(Invoice("A", "acme", 100_000, due), date(2026, 1, 15)) == 102_000
    # $1,000.00, 5 days past due: still on time, no fee.
    assert statement_total(Invoice("B", "acme", 100_000, due), date(2026, 1, 6)) == 100_000
    # $333.33, 30 days past due: $333.33 + $6.67.
    assert statement_total(Invoice("C", "acme", 33_333, due), date(2026, 1, 31)) == 34_000
    # $2,500.00, 30 days past due: fee capped at $40.00.
    assert statement_total(Invoice("D", "acme", 250_000, due), date(2026, 1, 31)) == 254_000
    # Zero and negative balances never incur a fee.
    assert statement_total(Invoice("E", "acme", 0, due), date(2026, 3, 1)) == 0
    assert statement_total(Invoice("F", "acme", -700, due), date(2026, 3, 1)) == -700


def test_is_late_boundary():
    inv = Invoice("INV-7", "acme", 10_000, date(2026, 1, 1))
    assert not is_late(inv, date(2026, 1, 1))  # due day
    assert not is_late(inv, date(2026, 1, 5))  # 4 days past due
    assert not is_late(inv, date(2026, 1, 6))  # 5 days: still on time
    assert is_late(inv, date(2026, 1, 7))      # 6 days: late


def test_is_late_before_due_and_ignores_balance():
    early = Invoice("INV-8", "acme", 10_000, date(2026, 1, 10))
    assert not is_late(early, date(2026, 1, 1))
    # Balance does not change lateness; the fee rules handle zero balances.
    zero = Invoice("INV-9", "acme", 0, date(2026, 1, 1))
    assert is_late(zero, date(2026, 2, 1))
