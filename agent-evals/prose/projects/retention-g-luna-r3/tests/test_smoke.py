from datetime import date

from retention import Record
from retention.policy import retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days():
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_support_ticket_retention_days():
    assert retention_days("support_tickets") == 180


def test_retention_days_rejects_unknown_category():
    try:
        retention_days("archives")
    except ValueError as error:
        assert str(error) == "Unknown retention category: archives"
    else:
        raise AssertionError("Unknown categories must raise ValueError")
