from datetime import date, timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_logs():
    assert retention_days("logs") == 14


def test_retention_days_support_tickets():
    assert retention_days("support_tickets") == 180


def test_retention_days_invoices():
    assert retention_days("invoices") == 2555


def test_retention_days_unknown_category_is_error():
    try:
        retention_days("unlisted")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_is_expired_logs_boundary():
    created = date(2026, 1, 1)
    last_kept_day = created + timedelta(days=14)
    first_expired_day = created + timedelta(days=15)
    assert not is_expired(Record("r1", "logs", created), last_kept_day)
    assert is_expired(Record("r1", "logs", created), first_expired_day)


def test_is_expired_support_tickets_boundary():
    created = date(2026, 1, 1)
    assert not is_expired(Record("r2", "support_tickets", created), created + timedelta(days=180))
    assert is_expired(Record("r2", "support_tickets", created), created + timedelta(days=181))


def test_is_expired_invoices_boundary():
    created = date(2019, 1, 1)
    assert not is_expired(Record("r3", "invoices", created), created + timedelta(days=2555))
    assert is_expired(Record("r3", "invoices", created), created + timedelta(days=2556))


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("r4", "unlisted", date(2026, 1, 1)), date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_purge_list_keeps_input_order():
    today = date(2026, 3, 1)
    records = [
        Record("a", "logs", date(2026, 1, 1)),            # expired
        Record("b", "logs", date(2026, 2, 20)),           # kept
        Record("c", "support_tickets", date(2025, 1, 1)), # expired
        Record("d", "invoices", date(2026, 1, 1)),        # kept
        Record("e", "logs", date(2026, 1, 10)),           # expired
    ]
    assert purge_list(records, today) == ["a", "c", "e"]


def test_purge_list_empty():
    assert purge_list([], date(2026, 3, 1)) == []


def test_support_tickets_period_matches_policy():
    assert retention_days("support_tickets") == 180
