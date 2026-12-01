"""Retention logic. Implements docs/POLICY.md."""
from datetime import date
from typing import Iterable, List

from .models import Record
from .utils import age_days

# Keep-for periods in days, from docs/POLICY.md "Retention periods".
_RETENTION_DAYS = {
    "logs": 14,
    "support_tickets": 180,
    "invoices": 2555,  # 7 years
}


def retention_days(category: str) -> int:
    """Return how many days records of `category` are kept.

    Raises ValueError for any category not listed in the policy; the policy
    forbids treating unknown categories as "keep forever".
    """
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return True iff `record` must be deleted on `today`.

    A record expires when its age in whole days is strictly more than its
    category's retention period, so it is still kept on the last day of the
    period. Raises ValueError for an unknown category.
    """
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> List[str]:
    """Return the ids of records that must be deleted on `today`, in input order.

    Raises ValueError if any record has an unknown category.
    """
    return [record.id for record in records if is_expired(record, today)]
