"""Date helpers."""
from datetime import date
from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day difference between today and created."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse a date from its ISO 8601 string representation."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a mapping containing its fields as strings."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
