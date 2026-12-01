"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from `start` to `end` (negative if
    `end` is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-8601 (YYYY-MM-DD) string into a `date`.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with id, customer, balance_cents, due.

    `balance_cents` may be an int or a string of digits; `due` is YYYY-MM-DD.
    Raises KeyError for a missing key and ValueError for a malformed value.
    """
    # Imported here: models imports this module (for fmt), so a top-level
    # import would be circular.
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),  # str or int; never float
        due=parse_date(row["due"]),
    )
