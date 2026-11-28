"""Date helpers."""
from datetime import date

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day difference from ``created`` to ``today``."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO-formatted date string."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, str]) -> Record:
    """Build a record from a mapping with id, category, and created fields."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
