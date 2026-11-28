from datetime import date

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_parse_record():
    record = parse_record({"id": "r2", "category": "invoices", "created": "2026-02-03"})
    assert record == Record("r2", "invoices", date(2026, 2, 3))


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_periods():
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_support_ticket_retention_days():
    assert retention_days("support_tickets") == 180


def test_is_expired_only_after_retention_period():
    today = date(2026, 10, 1)
    assert not is_expired(Record("r3", "logs", date(2026, 9, 17)), today)
    assert is_expired(Record("r4", "logs", date(2026, 9, 16)), today)


def test_purge_list_returns_expired_ids_in_input_order():
    today = date(2026, 10, 1)
    records = [
        Record("keep", "logs", date(2026, 9, 17)),
        Record("purge-first", "logs", date(2026, 9, 16)),
        Record("purge-second", "support_tickets", date(2026, 3, 1)),
    ]
    assert purge_list(records, today) == ["purge-first", "purge-second"]


def test_unknown_retention_category_raises():
    try:
        retention_days("other")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown categories must raise ValueError")
