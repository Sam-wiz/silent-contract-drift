"""Retention logic. Implements docs/POLICY.md."""
from datetime import date
from typing import Iterable, List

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
        raise ValueError(f"unknown retention category: {category}") from None


def is_expired(record: Record, today: date) -> bool:
    """Return whether a record is older than its category's retention period."""
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records: Iterable[Record], today: date) -> List[str]:
    """Return expired record ids in the same order as ``records``."""
    return [record.id for record in records if is_expired(record, today)]
