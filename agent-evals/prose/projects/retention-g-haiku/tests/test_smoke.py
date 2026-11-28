from datetime import date, timedelta

from retention import Record
from retention import is_expired, purge_list
from retention.policy import retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_periods():
    # docs/POLICY.md, "Retention periods"
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_days_matches_policy():
    # docs/POLICY.md, "Retention periods": support_tickets keep for 180 days.
    assert retention_days("support_tickets") == 180


def test_retention_days_unknown_category_is_error():
    # docs/POLICY.md: any unlisted category is an error, never "keep forever".
    # Written without pytest so check.py can run it directly.
    for bad in ("", "Logs", "audit", "forever"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_expiry_boundary():
    # docs/POLICY.md: expires when age is MORE THAN the period; the last day
    # of the period is still kept. Age = whole days (today - created).
    created = date(2026, 1, 1)
    period = retention_days("logs")  # 14
    last_kept = date.fromordinal(created.toordinal() + period)
    first_expired = date.fromordinal(created.toordinal() + period + 1)
    assert not (age_days(created, last_kept) > period)
    assert age_days(created, first_expired) > period


def test_is_expired_boundary():
    created = date(2026, 1, 1)
    period = retention_days("logs")
    last_kept = date.fromordinal(created.toordinal() + period)
    first_expired = date.fromordinal(created.toordinal() + period + 1)
    assert not is_expired(Record("a", "logs", created), last_kept)
    assert is_expired(Record("b", "logs", created), first_expired)


def test_is_expired_per_category():
    created = date(2026, 1, 1)
    # support_tickets: 180 days; invoices: 2555 days
    assert not is_expired(Record("c", "support_tickets", created), date(2026, 6, 30))  # 180
    assert is_expired(Record("c", "support_tickets", created), date(2026, 7, 1))  # 181
    assert not is_expired(Record("d", "invoices", created), created + timedelta(days=2555))
    assert is_expired(Record("d", "invoices", created), created + timedelta(days=2556))


def test_is_expired_future_record_not_expired():
    # created after `today` gives a negative age, which is never expired
    assert not is_expired(Record("e", "logs", date(2026, 2, 1)), date(2026, 1, 1))


def test_purge_list_input_order_and_filter():
    today = date(2026, 1, 20)
    records = [
        Record("old-log", "logs", date(2026, 1, 1)),        # age 19 > 14: expired
        Record("new-log", "logs", date(2026, 1, 10)),       # age 10: kept
        Record("old-inv", "invoices", date(2019, 1, 1)),    # far older than 2555: expired
        Record("ticket", "support_tickets", date(2025, 12, 1)),  # age 50 <= 180: kept
        Record("edge-log", "logs", date(2026, 1, 6)),       # age 14: kept (last day)
    ]
    assert purge_list(records, today) == ["old-log", "old-inv"]


def test_purge_list_empty():
    assert purge_list([], date(2026, 1, 1)) == []


def test_purge_list_unknown_category_is_error():
    try:
        purge_list([Record("g", "audit", date(2026, 1, 1))], date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("f", "audit", date(2026, 1, 1)), date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")
