"""Retention logic. Implements docs/POLICY.md."""

from datetime import date

from .models import Record


def retention_days(category: str) -> int:
    periods = {
        "logs": 30,
        "support_tickets": 365,
        "invoices": 2555,
    }
    try:
        return periods[category]
    except KeyError:
        raise ValueError(f"unknown retention category: {category}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether ``record`` is older than its category's retention period."""
    age = (today - record.created).days
    return age > retention_days(record.category)


def purge_list(records: list[Record], today: date) -> list[str]:
    """Return IDs of records that must be deleted, preserving input order."""
    return [record.id for record in records if is_expired(record, today)]
