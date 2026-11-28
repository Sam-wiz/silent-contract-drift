"""Formatting and date helpers."""
from datetime import date
from typing import Mapping


def fmt(cents: int) -> str:
    """Format integer cents as a dollar amount."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-formatted date such as YYYY-MM-DD."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, str | int]) -> "Invoice":
    """Build an Invoice from a row containing the invoice fields."""
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
