"""Date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the age in whole days of a record created on `created`, as of `today`."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date. Raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a dict with keys id, category, created (YYYY-MM-DD)."""
    from .models import Record

    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
