"""Retention logic. Implements docs/POLICY.md."""
from datetime import date
from typing import Iterable, List

from .models import Record
from .utils import age_days

# Keep-for periods in days, from docs/POLICY.md "Retention periods".
_RETENTION_DAYS = {
    "logs": 14,
    "support_tickets": 180,
    "invoices": 2555,
}


def retention_days(category: str) -> int:
    """Return the keep-for period in days for a category.

    Unlisted categories are an error, never "keep forever".
    """
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return True iff ``record`` must be deleted on ``today``.

    A record expires when its age in whole days is strictly greater than its
    category's keep-for period; on the last day of the period it is still kept.
    Raises ValueError for an unlisted category.
    """
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> List[str]:
    """Return the ids of records that must be deleted on ``today``, in input order.

    Raises ValueError if any record has an unlisted category.
    """
    return [record.id for record in records if is_expired(record, today)]
