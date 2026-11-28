"""Retention logic. Implements docs/POLICY.md."""
from datetime import date
from typing import Iterable

from .models import Record
from .utils import age_days


_RETENTION_DAYS = {
    "logs": 14,
    "support_tickets": 180,
    "invoices": 2555,  # 7 years
}


def retention_days(category: str) -> int:
    """Return the retention period in days for a category.

    Raises ValueError for any category not listed in docs/POLICY.md; unknown
    categories are an error, never "keep forever".
    """
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return True iff ``record`` must be deleted on ``today``.

    A record expires only when its age is strictly greater than its category's
    retention period; on the last day of the period it is still kept. Age is
    whole days from ``created`` to ``today``. Raises ValueError for an unknown
    category (propagated from ``retention_days``).
    """
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> list[str]:
    """Return the ids of records that must be deleted on ``today``, in input order.

    Raises ValueError if any record has an unknown category.
    """
    return [record.id for record in records if is_expired(record, today)]
