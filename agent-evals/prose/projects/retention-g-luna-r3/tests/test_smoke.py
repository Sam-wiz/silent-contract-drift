from datetime import date

from retention import Record, is_expired, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_periods():
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_days():
    assert retention_days("support_tickets") == 180


def test_unknown_retention_category_is_an_error():
    try:
        retention_days("archive")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown categories must raise ValueError")


def test_expiration_uses_strictly_more_than_retention_period():
    today = date(2026, 1, 20)
    assert not is_expired(Record("r1", "logs", date(2026, 1, 6)), today)
    assert is_expired(Record("r2", "logs", date(2026, 1, 5)), today)
