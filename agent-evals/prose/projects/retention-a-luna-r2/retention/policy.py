"""Retention logic. Implements docs/POLICY.md."""

from datetime import date

from .models import Record
from .utils import age_days


_RETENTION_DAYS = {
    "logs": 30,
    "support_tickets": 365,
    "invoices": 2555,
}


def retention_days(category: str) -> int:
    """Return the policy retention period for a category, in days."""
    try:
        return _RETENTION_DAYS[category]
    except KeyError:
        raise ValueError(f"Unknown retention category: {category!r}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether the record's age exceeds its category's retention period."""
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: list[Record], today: date) -> list[str]:
    """Return expired record IDs in the order the records were supplied."""
    return [record.id for record in records if is_expired(record, today)]
