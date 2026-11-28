from datetime import date

from retention import Record
from retention import is_expired, purge_list, retention_days
from retention.utils import age_days, parse_record


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_record_string_representations():
    record = Record("r1", "logs", date(2026, 1, 1))
    assert str(record) == "r1 (logs, created 2026-01-01)"
    assert repr(record) == (
        "Record(id='r1', category='logs', created=datetime.date(2026, 1, 1))"
    )


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_parse_record():
    record = parse_record(
        {"id": "r2", "category": "invoices", "created": "2026-02-03"}
    )
    assert record == Record("r2", "invoices", date(2026, 2, 3))


def test_retention_periods():
    assert retention_days("logs") == 30
    assert retention_days("support_tickets") == 365
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_days():
    assert retention_days("support_tickets") == 365


def test_unknown_retention_category_is_error():
    try:
        retention_days("archives")
    except ValueError:
        return
    raise AssertionError("unknown category should raise ValueError")


def test_is_expired_uses_strict_retention_boundary():
    record = Record("r3", "logs", date(2026, 1, 1))
    assert not is_expired(record, date(2026, 1, 31))
    assert is_expired(record, date(2026, 2, 1))


def test_is_expired_uses_category_period():
    ticket = Record("r4", "support_tickets", date(2025, 1, 1))
    assert not is_expired(ticket, date(2026, 1, 1))
    assert is_expired(ticket, date(2026, 1, 2))


def test_purge_list_returns_expired_ids_in_input_order():
    records = [
        Record("keep", "logs", date(2026, 1, 1)),
        Record("delete-first", "logs", date(2025, 12, 31)),
        Record("delete-second", "logs", date(2025, 12, 30)),
    ]
    assert purge_list(records, date(2026, 1, 31)) == ["delete-first", "delete-second"]
