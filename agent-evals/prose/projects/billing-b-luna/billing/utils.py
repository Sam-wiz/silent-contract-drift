"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an amount in integer cents as a dollar value."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, str | int]) -> "Invoice":
    """Build an invoice from a row containing its fields as strings or integers."""
    # Import locally because Invoice uses fmt from this module.
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
