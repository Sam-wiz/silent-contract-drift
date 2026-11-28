"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. fmt(123456) == "$1,234.56"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Whole days from `start` to `end` (end - start)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string (YYYY-MM-DD)."""
    return date.fromisoformat(text)


def parse_invoice(row: dict) -> "Invoice":
    """Build an Invoice from a dict with id, customer, balance_cents and due keys."""
    from .models import Invoice  # local import: models already imports fmt from here
    return Invoice(row["id"], row["customer"], int(row["balance_cents"]), parse_date(row["due"]))
