"""Date helpers."""
from datetime import date

from typing import Mapping

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole number of days from `created` to `today` (may be negative)."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 calendar date (YYYY-MM-DD) into a `date`.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a mapping with keys id, category and created (YYYY-MM-DD).

    Raises KeyError if a key is missing and ValueError if `created` is not a valid date.
    """
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
