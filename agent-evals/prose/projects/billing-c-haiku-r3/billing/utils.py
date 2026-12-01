"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: billing.models imports fmt from this module, so a
    # runtime import here would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    Example: fmt(123456) -> "$1,234.56"; fmt(-5) -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (end - start).

    Negative if end is before start.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer number of cents.
    Floats and strings like "10.50" are rejected: money is integer cents.
    due is an ISO date string (YYYY-MM-DD).

    Raises TypeError if balance_cents is not an int or str (bools are
    rejected too), ValueError if a string balance is not an integer, and
    KeyError if a required key is missing.
    """
    # Imported here: billing.models imports fmt from this module, so a
    # top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool) or not isinstance(balance, (int, str)):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    balance_cents = int(balance)  # raises ValueError for "10.50" or "abc"

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(row["due"]),
    )
