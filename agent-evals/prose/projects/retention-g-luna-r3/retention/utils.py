"""Date helpers."""
from datetime import date
from typing import Any

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day difference between today and a creation date."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO-formatted date string into a date."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, Any]) -> Record:
    """Build a Record from a row containing id, category, and created fields."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
