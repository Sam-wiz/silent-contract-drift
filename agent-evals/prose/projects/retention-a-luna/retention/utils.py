"""Date helpers."""
from datetime import date
from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day age from ``created`` through ``today``."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse a date in ISO format (YYYY-MM-DD)."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a record from a mapping containing id, category, and created."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
