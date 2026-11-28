"""Date helpers."""
from datetime import date
from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole number of days from `created` to `today`."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a `date`."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a dict with keys id, category, created (YYYY-MM-DD)."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
