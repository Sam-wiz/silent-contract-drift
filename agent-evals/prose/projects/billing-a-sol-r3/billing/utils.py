"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar amount with two decimal places."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the signed number of whole days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string."""
    return date.fromisoformat(text)


def parse_invoice(row: dict[str, str | int]) -> Invoice:
    """Build an invoice from a row containing its ID, customer, balance, and due date."""
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
