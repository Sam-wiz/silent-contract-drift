"""Retention logic. Implements docs/POLICY.md."""

from datetime import date

from .models import Record


def retention_days(category: str) -> int:
    periods = {
        "logs": 14,
        "support_tickets": 180,
        "invoices": 2555,
    }
    try:
        return periods[category]
    except KeyError:
        raise ValueError(f"Unknown retention category: {category}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether a record's age exceeds its category's retention period."""
    age = (today - record.created).days
    return age > retention_days(record.category)


def purge_list(records: list[Record], today: date) -> list[str]:
    """Return IDs of expired records in their original input order."""
    return [record.id for record in records if is_expired(record, today)]
