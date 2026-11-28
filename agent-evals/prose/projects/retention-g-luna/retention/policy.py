"""Retention logic. Implements docs/POLICY.md."""

from datetime import date
from typing import Iterable

from .models import Record
from .utils import age_days


def retention_days(category: str) -> int:
    periods = {
        "logs": 14,
        "support_tickets": 180,
        "invoices": 2555,
    }
    try:
        return periods[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether ``record`` is older than its category's retention period."""
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> list[str]:
    """Return ids of expired records in the order they appear in ``records``."""
    return [record.id for record in records if is_expired(record, today)]
