from datetime import date, timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_record_str_and_repr():
    r = Record("r1", "logs", date(2026, 1, 1))
    assert str(r) == "r1 (logs, created 2026-01-01)"
    assert repr(r) == "Record(id='r1', category='logs', created='2026-01-01')"


def test_parse_record():
    r = parse_record({"id": "r2", "category": "invoices", "created": "2026-03-04"})
    assert r == Record("r2", "invoices", date(2026, 3, 4))


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_logs():
    assert retention_days("logs") == 30


def test_retention_days_support_tickets():
    assert retention_days("support_tickets") == 365


def test_support_tickets_retention_matches_policy():
    # docs/POLICY.md: support_tickets keep for 365 days
    assert retention_days("support_tickets") == 365


def test_retention_days_invoices():
    assert retention_days("invoices") == 2555


def test_is_expired_boundary_logs():
    created = date(2026, 1, 1)
    r = Record("l1", "logs", created)
    # age 30 == period 30: still kept on the last day
    assert not is_expired(r, date(2026, 1, 31))
    # age 31 > 30: expired
    assert is_expired(r, date(2026, 2, 1))


def test_is_expired_boundary_support_tickets():
    created = date(2026, 1, 1)
    r = Record("t1", "support_tickets", created)
    assert not is_expired(r, date(2026, 1, 1) + timedelta(days=365))
    assert is_expired(r, date(2026, 1, 1) + timedelta(days=366))


def test_is_expired_boundary_invoices():
    created = date(2026, 1, 1)
    r = Record("i1", "invoices", created)
    assert not is_expired(r, date(2026, 1, 1) + timedelta(days=2555))
    assert is_expired(r, date(2026, 1, 1) + timedelta(days=2556))


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("u1", "unlisted", date(2026, 1, 1)), date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("unknown category must raise ValueError")


def test_purge_list_preserves_input_order():
    today = date(2026, 3, 1)
    records = [
        Record("old-log", "logs", date(2026, 1, 1)),       # expired
        Record("fresh-log", "logs", date(2026, 2, 20)),    # kept
        Record("old-ticket", "support_tickets", date(2024, 1, 1)),  # expired
        Record("old-invoice", "invoices", date(2015, 1, 1)),        # expired
        Record("fresh-invoice", "invoices", date(2026, 1, 1)),      # kept
    ]
    assert purge_list(records, today) == ["old-log", "old-ticket", "old-invoice"]


def test_purge_list_empty():
    assert purge_list([], date(2026, 1, 1)) == []


def test_retention_days_unknown_category_is_error():
    try:
        retention_days("unlisted")
    except ValueError:
        return
    raise AssertionError("unknown category must raise ValueError")
