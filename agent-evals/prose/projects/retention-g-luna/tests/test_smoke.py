from datetime import date

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_record_string_representations():
    record = Record("r1", "logs", date(2026, 1, 1))
    assert str(record) == "Record r1 (logs), created 2026-01-01"
    assert repr(record) == "Record(id='r1', category='logs', created=datetime.date(2026, 1, 1))"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_parse_record():
    record = parse_record({"id": "r2", "category": "invoices", "created": "2025-02-03"})
    assert record == Record("r2", "invoices", date(2025, 2, 3))


def test_retention_periods():
    assert retention_days("logs") == 14
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_period():
    assert retention_days("support_tickets") == 180


def test_expiry_uses_strictly_more_than_period():
    record = Record("r3", "logs", date(2026, 1, 1))
    assert not is_expired(record, date(2026, 1, 15))
    assert is_expired(record, date(2026, 1, 16))


def test_purge_list_preserves_input_order():
    records = [
        Record("keep", "logs", date(2026, 1, 10)),
        Record("delete-a", "logs", date(2026, 1, 1)),
        Record("delete-b", "support_tickets", date(2025, 7, 1)),
    ]
    assert purge_list(records, date(2026, 1, 20)) == ["delete-a", "delete-b"]


def test_unknown_retention_category_is_error():
    try:
        retention_days("other")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown categories must raise ValueError")
