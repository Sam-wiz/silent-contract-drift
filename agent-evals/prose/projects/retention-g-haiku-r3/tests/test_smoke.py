from datetime import date

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_periods():
    # docs/POLICY.md "Retention periods"
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_retention_days_support_tickets_literal():
    # docs/POLICY.md: support_tickets kept for 180 days.
    assert retention_days("support_tickets") == 180


def test_retention_days_unknown_category_is_error():
    # POLICY.md: unlisted categories are an error, never "keep forever".
    try:
        retention_days("backups")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unlisted category")


def test_is_expired_boundary():
    # logs: 14 days. Day 14 is still kept; day 15 expires.
    today = date(2026, 12, 1)
    assert not is_expired(Record("a", "logs", date(2026, 11, 17)), today)  # age 14
    assert is_expired(Record("b", "logs", date(2026, 11, 16)), today)  # age 15


def test_is_expired_support_tickets_boundary():
    today = date(2026, 12, 1)
    # 180 days before 2026-12-01 is 2026-06-04.
    assert not is_expired(Record("c", "support_tickets", date(2026, 6, 4)), today)
    assert is_expired(Record("d", "support_tickets", date(2026, 6, 3)), today)


def test_purge_list_input_order():
    today = date(2026, 12, 1)
    records = [
        Record("keep-log", "logs", date(2026, 11, 20)),  # age 11
        Record("exp-log", "logs", date(2026, 11, 1)),  # age 30
        Record("keep-inv", "invoices", date(2026, 11, 1)),  # age 30
        Record("exp-ticket", "support_tickets", date(2026, 1, 1)),  # age 334
        Record("exp-log2", "logs", date(2026, 10, 1)),  # age 61
    ]
    assert purge_list(records, today) == ["exp-log", "exp-ticket", "exp-log2"]


def test_purge_list_empty():
    assert purge_list([], date(2026, 12, 1)) == []


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("e", "backups", date(2026, 1, 1)), date(2026, 12, 1))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unlisted category")
