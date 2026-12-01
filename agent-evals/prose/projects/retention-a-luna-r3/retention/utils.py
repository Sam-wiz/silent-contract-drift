"""Date helpers."""
from datetime import date

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day difference between two dates."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse a date from an ISO-formatted string."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, str]) -> Record:
    """Build a record from a mapping of its fields."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
