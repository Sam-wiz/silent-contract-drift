"""Date helpers."""
from datetime import date
from typing import Any

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the age in whole days of a record created on `created`, as of `today`."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO `YYYY-MM-DD` string into a date."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, Any]) -> Record:
    """Build a Record from a dict with keys id, category and created (YYYY-MM-DD)."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
