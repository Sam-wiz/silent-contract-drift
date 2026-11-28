"""Retention logic. Implements docs/POLICY.md."""
from datetime import date
from typing import Iterable

from .models import Record
from .utils import age_days

# Keep-for periods from docs/POLICY.md, "Retention periods".
_RETENTION_DAYS = {
    "logs": 30,
    "support_tickets": 365,
    "invoices": 2555,
}


def retention_days(category: str) -> int:
    """Return the keep-for period in days for a category.

    Unlisted categories are an error, never "keep forever" (POLICY.md).
    """
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """True iff `record` must be deleted on `today`.

    A record expires when its age in whole days is strictly greater than its
    category's keep-for period; on the last day of the period it is kept.
    Raises ValueError for an unlisted category (via retention_days).
    """
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> list[str]:
    """Return the ids of records that must be deleted on `today`, in input order.

    Raises ValueError for an unlisted category (via is_expired).
    """
    return [r.id for r in records if is_expired(r, today)]
