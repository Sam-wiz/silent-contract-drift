"""Retention logic. Implements docs/POLICY.md."""
from __future__ import annotations

from datetime import date
from typing import Iterable

from .models import Record
from .utils import age_days


_RETENTION_DAYS = {
    "logs": 30,
    "support_tickets": 365,
    "invoices": 2555,  # 7 years
}


def retention_days(category: str) -> int:
    """Return the retention period in days for a category.

    Unknown categories are an error, never "keep forever" (docs/POLICY.md).
    """
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return True iff ``record`` must be deleted on ``today``.

    A record expires when its age is strictly more than its category's period;
    on the last day of the period it is still kept (docs/POLICY.md).
    Raises ``ValueError`` for an unknown category.
    """
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> list[str]:
    """Return the ids of records that must be deleted on ``today``, in input order.

    Raises ``ValueError`` if any record has an unknown category.
    """
    return [r.id for r in records if is_expired(r, today)]
