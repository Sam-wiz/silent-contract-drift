"""Formatting and date helpers."""
from datetime import date
from typing import Any, Dict


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. -$1,234.56."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Dict[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with id, customer, balance_cents, due."""
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
