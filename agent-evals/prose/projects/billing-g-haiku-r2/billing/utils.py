"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    Example: 123456 -> "$1,234.56"; -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end (end - start).

    The result is negative when end is before start.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents (e.g. "-1234").
    due must be an ISO date string, YYYY-MM-DD.

    Raises TypeError if balance_cents is not an int or integer string, and
    ValueError if a string balance is not a valid integer.
    """
    # Imported here: models imports fmt from this module, so a top-level
    # import of Invoice would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an int or integer string")
    if isinstance(balance, str):
        balance = int(balance.strip())  # raises ValueError on "12.50" etc.
    elif not isinstance(balance, int):
        raise TypeError("balance_cents must be an int or integer string")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
