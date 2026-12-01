"""Date helpers."""
from datetime import date
from typing import Any, Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day age from ``created`` through ``today``."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string into a date."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, Any]) -> Record:
    """Build a Record from a mapping with id, category, and created fields."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
