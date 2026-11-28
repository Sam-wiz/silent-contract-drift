from datetime import date

from datetime import timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_per_policy():
    # docs/POLICY.md, "Retention periods"
    assert retention_days("logs") == 14
    assert retention_days("support_tickets") == 180
    assert retention_days("invoices") == 2555


def test_support_tickets_retention_is_180_days():
    # docs/POLICY.md: support_tickets keep for 180 days.
    assert retention_days("support_tickets") == 180


def test_is_expired_boundary():
    today = date(2026, 12, 1)
    for category, period in [("logs", 14), ("support_tickets", 180), ("invoices", 2555)]:
        # On the last day of the period the record is still kept.
        kept = Record("k", category, today - timedelta(days=period))
        assert not is_expired(kept, today), category
        # One day past the period it must be deleted.
        gone = Record("g", category, today - timedelta(days=period + 1))
        assert is_expired(gone, today), category


def test_is_expired_new_and_future_records_kept():
    today = date(2026, 12, 1)
    assert not is_expired(Record("n", "logs", today), today)
    assert not is_expired(Record("f", "logs", today + timedelta(days=5)), today)


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("u", "archive", date(2026, 1, 1)), date(2026, 12, 1))
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown category")


def test_purge_list_input_order():
    today = date(2026, 12, 1)
    records = [
        Record("a", "logs", today - timedelta(days=15)),          # expired
        Record("b", "logs", today - timedelta(days=14)),          # last day, kept
        Record("c", "invoices", today - timedelta(days=2556)),    # expired
        Record("d", "support_tickets", today - timedelta(days=181)),  # expired
        Record("e", "support_tickets", today),                    # new, kept
    ]
    assert purge_list(records, today) == ["a", "c", "d"]
    assert purge_list([], today) == []


def test_retention_days_unknown_category_is_error():
    # Unlisted categories must raise, never mean "keep forever".
    for bad in ["", "Logs", "log", "archive", "invoice"]:
        try:
            retention_days(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")
