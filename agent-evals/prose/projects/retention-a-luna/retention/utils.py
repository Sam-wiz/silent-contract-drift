"""Date helpers."""
from datetime import date
from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day age from ``created`` to ``today``."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO-formatted date string."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a record from a mapping containing its ID, category, and date."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
