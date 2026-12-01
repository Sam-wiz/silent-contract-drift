"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Only for type checkers: models imports this module, so importing it at runtime would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 123456 -> "$1,234.56"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string in YYYY-MM-DD form."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or an integer string; due is YYYY-MM-DD.
    """
    # Imported here: models imports this module, so a top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance)  # rejects decimals such as "12.50"
    elif isinstance(balance, bool) or not isinstance(balance, int):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
