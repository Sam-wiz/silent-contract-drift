"""Date helpers."""
from datetime import date

from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the whole-day difference between today and the creation date."""
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse a date in ISO YYYY-MM-DD format."""
    return date.fromisoformat(text)


def parse_record(row: dict[str, str]) -> Record:
    """Build a Record from a row containing id, category, and ISO created date."""
    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
