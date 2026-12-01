from datetime import date

from retention import Record
from retention import is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_record_string_representations():
    record = Record("r1", "logs", date(2026, 1, 1))
    assert str(record) == "logs record r1 created 2026-01-01"
    assert repr(record) == "Record(id='r1', category='logs', created=datetime.date(2026, 1, 1))"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_parse_record():
    record = parse_record({"id": "r2", "category": "invoices", "created": "2026-02-03"})
    assert record == Record("r2", "invoices", date(2026, 2, 3))


def test_retention_days():
    assert retention_days("logs") == 30
    assert retention_days("support_tickets") == 365
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_days():
    assert retention_days("support_tickets") == 365


def test_retention_days_rejects_unknown_category():
    try:
        retention_days("unknown")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown categories must raise ValueError")


def test_is_expired_retains_record_on_last_policy_day():
    record = Record("r3", "logs", date(2026, 1, 1))
    assert not is_expired(record, date(2026, 1, 31))


def test_is_expired_deletes_record_after_policy_period():
    record = Record("r4", "logs", date(2026, 1, 1))
    assert is_expired(record, date(2026, 2, 1))


def test_purge_list_returns_expired_ids_in_input_order():
    records = [
        Record("first", "logs", date(2026, 1, 1)),
        Record("kept", "logs", date(2026, 2, 1)),
        Record("second", "logs", date(2026, 1, 2)),
    ]
    assert purge_list(records, date(2026, 2, 2)) == ["first", "second"]
