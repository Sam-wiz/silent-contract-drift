"""Date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from .models import Record


def age_days(created: date, today: date) -> int:
    """Return the age in whole days from ``created`` to ``today``.

    Negative if ``today`` is before ``created``.
    """
    return (today - created).days


def parse_date(text: str) -> date:
    """Parse an ISO ``YYYY-MM-DD`` string into a ``date``.

    Raises ``ValueError`` if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_record(row: Mapping[str, str]) -> Record:
    """Build a Record from a dict with keys id, category and created (YYYY-MM-DD).

    Raises ``KeyError`` if a key is missing and ``ValueError`` if ``created``
    is not a valid ISO date.
    """
    from .models import Record

    return Record(
        id=row["id"],
        category=row["category"],
        created=parse_date(row["created"]),
    )
