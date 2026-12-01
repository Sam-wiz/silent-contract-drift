from datetime import date

from retention import Record, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_logs():
    assert retention_days("logs") == 30


def test_retention_days_support_tickets():
    assert retention_days("support_tickets") == 365


def test_retention_days_invoices():
    assert retention_days("invoices") == 2555


def test_retention_days_unknown_category_is_error():
    for bad in ("unknown", ""):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
