"""Date helpers."""
from datetime import date
from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the age in whole days of something created on `created`, as of `today`."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a dict with keys id, category and created (YYYY-MM-DD)."""
    return Record(row["id"], row["category"], parse_date(row["created"]))
