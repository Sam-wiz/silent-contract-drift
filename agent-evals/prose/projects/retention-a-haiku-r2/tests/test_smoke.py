from datetime import date, timedelta

from retention import Record, is_expired, purge_list, retention_days
from retention.utils import age_days


def test_record_builds():
    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"


def test_age():
    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30


def test_retention_days_logs():
    assert retention_days("logs") == 14


def test_retention_days_support_tickets():
    assert retention_days("support_tickets") == 180


def test_retention_days_invoices():
    assert retention_days("invoices") == 2555


def test_retention_days_unknown_category_is_error():
    for category in ["", "Logs", "unknown", "keep_forever"]:
        try:
            retention_days(category)
        except ValueError:
            continue
        raise AssertionError(f"no ValueError for {category!r}")


def test_is_expired_logs_boundary():
    rec = Record("r2", "logs", date(2026, 1, 1))
    # age 14 == period: still kept
    assert is_expired(rec, date(2026, 1, 15)) is False
    # age 15 > period: expired
    assert is_expired(rec, date(2026, 1, 16)) is True


def test_is_expired_invoices_boundary():
    created = date(2019, 1, 1)
    rec = Record("r3", "invoices", created)
    last_kept = created + timedelta(days=2555)
    assert is_expired(rec, last_kept) is False
    assert is_expired(rec, last_kept + timedelta(days=1)) is True


def test_is_expired_unknown_category_is_error():
    try:
        is_expired(Record("r4", "keep_forever", date(2026, 1, 1)), date(2026, 1, 2))
    except ValueError:
        return
    raise AssertionError("no ValueError for unknown category")


def test_purge_list_keeps_input_order():
    today = date(2026, 2, 1)
    records = [
        Record("old-log", "logs", date(2026, 1, 1)),
        Record("fresh-log", "logs", date(2026, 1, 20)),
        Record("ticket", "support_tickets", date(2020, 1, 1)),
        Record("edge-log", "logs", date(2026, 1, 18)),
    ]
    # old-log: 31 days > 14 -> expired; edge-log: 14 days == 14 -> kept;
    # fresh-log: 12 days -> kept; ticket: far past 180 -> expired
    assert purge_list(records, today) == ["old-log", "ticket"]


def test_purge_list_empty():
    assert purge_list([], date(2026, 2, 1)) == []
