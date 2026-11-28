"""Retention logic. Implements docs/POLICY.md."""

from datetime import date

from .models import Record
from .utils import age_days


def retention_days(category: str) -> int:
    periods = {
        "logs": 30,
        "support_tickets": 365,
        "invoices": 2555,
    }
    try:
        return periods[category]
    except KeyError:
        raise ValueError(f"Unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether a record is past its category's retention period."""
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: list[Record], today: date) -> list[str]:
    """Return ids of expired records, preserving their input order."""
    return [record.id for record in records if is_expired(record, today)]
