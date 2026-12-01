from datetime import date

from retention import Record
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_periods():
    from retention.policy import retention_days

    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_retention_days_support_tickets_matches_policy():
    from retention.policy import retention_days

    # docs/POLICY.md, "Retention periods": support_tickets = 180 days.
    assert retention_days("support_tickets") == 180


def test_retention_days_unknown_category_is_error():
    from retention.policy import retention_days

    for bad in ("", "LOGS", "audit", "forever"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
