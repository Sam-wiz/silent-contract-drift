"""Formatting and date helpers."""
from datetime import date
from typing import Any, Mapping


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts are rendered with a leading minus: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date; raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":  # noqa: F821
    """Build an Invoice from a dict with id, customer, balance_cents, due.

    balance_cents may be an int or a string of digits (money is integer
    cents, so floats are rejected). due is YYYY-MM-DD.
    """
    from .models import Invoice  # local import: models imports this module

    balance = row["balance_cents"]
    if isinstance(balance, bool) or isinstance(balance, float):
        raise TypeError("balance_cents must be an int or a string of integer cents")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(balance),
        due=parse_date(row["due"]),
    )
