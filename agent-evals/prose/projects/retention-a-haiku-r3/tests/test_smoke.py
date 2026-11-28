from datetime import date

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_periods():
    # docs/POLICY.md, "Retention periods"
    assert retention_days("logs") == 30
    assert retention_days("support_tickets") == 365
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_literal():
    # docs/POLICY.md, "Retention periods": support_tickets = 365 days.
    assert retention_days("support_tickets") == 365


def test_retention_unknown_category_is_error():
    # Unlisted categories must error, never "keep forever".
    for bad in ("", "Logs", "forever", "audit"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_is_expired_boundary():
    # Kept on the last day of the period, expired the day after.
    created = date(2026, 1, 1)
    assert not is_expired(Record("r", "logs", created), date(2026, 1, 31))  # age 30
    assert is_expired(Record("r", "logs", created), date(2026, 2, 1))  # age 31
    assert not is_expired(Record("r", "invoices", created), date(2026, 1, 1))


def test_purge_list_keeps_input_order():
    created = date(2026, 1, 1)
    records = [
        Record("old-log", "logs", created),  # expired on 2026-02-01
        Record("new-log", "logs", date(2026, 1, 20)),  # kept
        Record("old-ticket", "support_tickets", created),  # kept
        Record("old-invoice", "invoices", date(2019, 1, 1)),  # expired
    ]
    assert purge_list(records, date(2026, 2, 1)) == ["old-log", "old-invoice"]
    assert purge_list([], date(2026, 2, 1)) == []
