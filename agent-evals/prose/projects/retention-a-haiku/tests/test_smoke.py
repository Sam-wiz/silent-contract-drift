from datetime import date, timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_record_str():
    r = Record("r1", "logs", date(2026, 1, 1))
    assert str(r) == "r1 (logs, created 2026-01-01)"


def test_record_repr():
    r = Record("r1", "logs", date(2026, 1, 1))
    assert repr(r) == "Record(id='r1', category='logs', created=datetime.date(2026, 1, 1))"


def test_parse_record():
    r = parse_record({"id": "r2", "category": "invoices", "created": "2026-03-04"})
    assert r == Record("r2", "invoices", date(2026, 3, 4))


def test_parse_record_bad_date_is_error():
    try:
        parse_record({"id": "r3", "category": "logs", "created": "04/03/2026"})
    except ValueError:
        return
    raise AssertionError("expected ValueError for non-ISO date")


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_logs():
    assert retention_days("logs") == 30


def test_retention_days_support_tickets():
    assert retention_days("support_tickets") == 365


def test_retention_days_support_tickets_matches_policy_literal():
    # docs/POLICY.md: support_tickets are kept for 365 days.
    assert retention_days("support_tickets") == 365


def test_retention_days_invoices():
    assert retention_days("invoices") == 2555


def test_is_expired_boundaries():
    # created 2026-01-01; logs keep 30 days, so day 30 is kept and day 31 expires.
    r = Record("b1", "logs", date(2026, 1, 1))
    assert not is_expired(r, date(2026, 1, 31))  # age 30: last day, kept
    assert is_expired(r, date(2026, 2, 1))  # age 31: expired


def test_is_expired_support_tickets_boundary():
    r = Record("b2", "support_tickets", date(2025, 1, 1))
    assert not is_expired(r, date(2025, 1, 1) + timedelta(days=365))
    assert is_expired(r, date(2025, 1, 1) + timedelta(days=366))


def test_is_expired_invoices_boundary():
    r = Record("b3", "invoices", date(2019, 1, 1))
    assert not is_expired(r, date(2019, 1, 1) + timedelta(days=2555))
    assert is_expired(r, date(2019, 1, 1) + timedelta(days=2556))


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("b4", "forever", date(2026, 1, 1)), date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_purge_list_input_order_and_boundaries():
    today = date(2026, 2, 1)
    records = [
        Record("late", "logs", date(2026, 1, 20)),  # age 12: kept
        Record("old", "logs", date(2025, 12, 31)),  # age 32: expired
        Record("edge", "logs", date(2026, 1, 2)),  # age 30: last day, kept
        Record("ancient", "invoices", date(2019, 1, 1)),  # age 2588: expired
        Record("tick", "support_tickets", date(2025, 1, 1)),  # age 396: expired
    ]
    assert purge_list(records, today) == ["old", "ancient", "tick"]


def test_purge_list_empty_and_unknown_category():
    assert purge_list([], date(2026, 1, 1)) == []
    try:
        purge_list([Record("x", "forever", date(2026, 1, 1))], date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_retention_days_unknown_category_is_error():
    # POLICY.md: an unlisted category is an error, never "keep forever".
    for bad in ("forever", "", "Logs", "log"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
