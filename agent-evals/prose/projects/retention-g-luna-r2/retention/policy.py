"""Retention logic. Implements docs/POLICY.md."""

from datetime import date
from typing import Iterable

from .models import Record
from .utils import age_days

_RETENTION_DAYS = {
    "logs": 14,
    "support_tickets": 180,
    "invoices": 2555,
}


def retention_days(category: str) -> int:
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"Unknown retention category: {category}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether record age exceeds its category's retention period."""
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> list[str]:
    """Return ids of expired records, preserving their input order."""
    return [record.id for record in records if is_expired(record, today)]
