"""Formatting and date helpers."""
from datetime import date
from typing import TypedDict


class InvoiceRow(TypedDict):
    """Raw invoice fields accepted by :func:`parse_invoice`."""

    id: str
    customer: str
    balance_cents: str | int
    due: str


def fmt(cents: int) -> str:
    """Format an integer number of cents as a dollar amount."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from ``start`` to ``end``."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a date in ISO YYYY-MM-DD format."""
    return date.fromisoformat(text)


def parse_invoice(row: InvoiceRow) -> "Invoice":
    """Build an Invoice from a row of invoice fields."""
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
