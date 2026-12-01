from datetime import date, timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_periods_match_policy():
    # docs/POLICY.md, "Retention periods"
    assert retention_days("logs") == 30
    assert retention_days("support_tickets") == 365
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_days():
    # docs/POLICY.md: support_tickets keep for 365 days
    assert retention_days("support_tickets") == 365


def test_is_expired_boundary():
    created = date(2026, 1, 1)
    # logs: 30 days. Last day of the period is kept; one day over expires.
    assert not is_expired(Record("a", "logs", created), date(2026, 1, 31))
    assert is_expired(Record("a", "logs", created), date(2026, 2, 1))
    # invoices: 2555 days.
    assert not is_expired(Record("b", "invoices", created), date(2026, 1, 1) + timedelta(days=2555))
    assert is_expired(Record("b", "invoices", created), date(2026, 1, 1) + timedelta(days=2556))


def test_purge_list_keeps_input_order():
    today = date(2026, 3, 1)
    records = [
        Record("keep", "logs", date(2026, 2, 20)),       # 9 days old
        Record("old_log", "logs", date(2026, 1, 1)),     # 59 days old
        Record("ticket", "support_tickets", date(2025, 1, 1)),  # 424 days old
        Record("invoice", "invoices", date(2026, 1, 1)),  # kept
        Record("old_log2", "logs", date(2025, 12, 1)),   # expired
    ]
    assert purge_list(records, today) == ["old_log", "ticket", "old_log2"]
    assert purge_list([], today) == []


def test_unknown_category_raises():
    for bad in ("keep_forever", "LOGS", "", "other"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
