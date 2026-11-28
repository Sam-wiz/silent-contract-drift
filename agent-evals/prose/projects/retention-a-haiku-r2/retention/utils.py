"""Date helpers."""
import re
from datetime import date

from .models import Record

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def age_days(created: date, today: date) -> int:
    """Return the whole number of days from ``created`` to ``today``."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (e.g. ``2026-01-31``) into a ``date``."""
    return date.fromisoformat(text)


def parse_record(row: dict) -> Record:
    """Build a Record from a dict with keys id, category and created (YYYY-MM-DD).

    Raises ValueError if ``created`` is not a strictly formatted YYYY-MM-DD
    date string or is not a valid calendar date. Raises KeyError if a key is
    missing.
    """
    created = row["created"]
    if not isinstance(created, str) or not _ISO_DATE.fullmatch(created):
        raise ValueError(f"created must be YYYY-MM-DD, got {created!r}")
    return Record(id=row["id"], category=row["category"], created=parse_date(created))
