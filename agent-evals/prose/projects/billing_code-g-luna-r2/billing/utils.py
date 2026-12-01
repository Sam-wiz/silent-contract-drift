"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer cent amount as a dollar value."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: dict[str, str | int]) -> Invoice:
    """Build an Invoice from a row containing invoice fields."""
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
