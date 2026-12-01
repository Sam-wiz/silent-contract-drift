"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer-cent amount as a dollar string."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole-day difference from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-formatted calendar date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, str | int]) -> Invoice:
    """Build an invoice from a row containing invoice fields."""
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
