from datetime import date

from retention import Record
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_periods():
    from retention import retention_days

    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_retention_days_support_tickets_matches_policy():
    from retention import retention_days

    # docs/POLICY.md: support_tickets keep for 180 days.
    assert retention_days("support_tickets") == 180


def test_retention_days_unknown_category_is_error():
    from retention import retention_days

    for bad in ("", "Logs", "audit", "keep_forever"):
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_retention_days_expiry_boundary():
    # POLICY.md: expires when age is MORE than the period; last day is kept.
    from retention.utils import age_days
    from retention import retention_days

    created = date(2026, 1, 1)
    period = retention_days("logs")
    last_kept = date.fromordinal(created.toordinal() + period)
    first_expired = date.fromordinal(created.toordinal() + period + 1)
    assert age_days(created, last_kept) == period
    assert not age_days(created, last_kept) > period
    assert age_days(created, first_expired) > period


def test_is_expired_boundaries():
    from retention import Record, is_expired

    for category, period in (("logs", 14), ("support_tickets", 180), ("invoices", 2555)):
        r = Record("x", category, date(2026, 1, 1))
        last_kept = date.fromordinal(r.created.toordinal() + period)
        first_expired = date.fromordinal(r.created.toordinal() + period + 1)
        assert not is_expired(r, last_kept), category
        assert is_expired(r, first_expired), category


def test_is_expired_same_day_and_future_not_expired():
    from retention import Record, is_expired

    r = Record("x", "logs", date(2026, 1, 10))
    assert not is_expired(r, date(2026, 1, 10))
    assert not is_expired(r, date(2026, 1, 1))


def test_purge_list_input_order_and_boundaries():
    from retention import Record, purge_list

    today = date(2026, 6, 1)
    records = [
        Record("old_log", "logs", date(2026, 5, 1)),        # 31 days > 14: expired
        Record("fresh_log", "logs", date(2026, 5, 25)),     # 7 days: kept
        Record("edge_ticket", "support_tickets", date(2025, 12, 3)),  # exactly 180 days: kept
        Record("old_invoice", "invoices", date(2019, 1, 1)),  # > 2555 days: expired
        Record("new_invoice", "invoices", date(2026, 1, 1)),
    ]
    assert purge_list(records, today) == ["old_log", "old_invoice"]
    assert purge_list([], today) == []
    # Input order is kept, not sorted.
    assert purge_list(list(reversed(records)), today) == ["old_invoice", "old_log"]


def test_purge_list_unknown_category_is_error():
    from retention import Record, purge_list

    try:
        purge_list([Record("x", "audit", date(2026, 1, 1))], date(2026, 6, 1))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_is_expired_unknown_category_is_error():
    from retention import Record, is_expired

    try:
        is_expired(Record("x", "audit", date(2026, 1, 1)), date(2026, 6, 1))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_record_str_and_repr():
    r = Record("r1", "logs", date(2026, 1, 2))
    assert str(r) == "r1 (logs, created 2026-01-02)"
    assert repr(r) == "Record(id='r1', category='logs', created=date(2026, 1, 2))"


def test_parse_record():
    from retention.utils import parse_record

    row = {"id": "r2", "category": "invoices", "created": "2026-03-04"}
    assert parse_record(row) == Record("r2", "invoices", date(2026, 3, 4))
