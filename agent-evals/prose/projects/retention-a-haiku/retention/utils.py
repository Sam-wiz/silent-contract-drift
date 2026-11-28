"""Date helpers."""
from datetime import date
from typing import Any

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole days from `created` to `today` (negative if `created` is later)."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 calendar date (YYYY-MM-DD). Raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, Any]) -> Record:
    """Build a Record from a dict with keys id, category, created (YYYY-MM-DD).

    Raises KeyError if a key is missing and ValueError if `created` is not a valid date.
    """
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
