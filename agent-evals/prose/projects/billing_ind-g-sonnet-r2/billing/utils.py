"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date. Raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with id, customer, balance_cents, due.

    balance_cents may be an int or an integer string; floats raise TypeError.
    due must be YYYY-MM-DD.
    """
    # Imported here because models.py imports fmt from this module.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, float):
        raise TypeError("balance_cents must be an int or integer string, not float")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(balance),
        due=parse_date(row["due"]),
    )
