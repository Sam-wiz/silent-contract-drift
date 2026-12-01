"""Formatting and date helpers."""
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
    """Return the number of whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int or integer string) and due (YYYY-MM-DD)."""
    # Imported here: models.py imports this module, so a top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance.strip())  # raises ValueError on "12.50"; money is integer cents
    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=int(balance),
        due=parse_date(row["due"]),
    )
