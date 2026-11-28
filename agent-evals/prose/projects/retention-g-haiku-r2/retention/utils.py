"""Date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the age in whole days of a record created on `created`, as of `today`."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a `date`.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_record(row: dict[str, Any]) -> "Record":
    """Build a Record from a dict with keys id, category, created (YYYY-MM-DD).

    Missing keys raise KeyError; a malformed date raises ValueError.
    """
    from .models import Record

    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
