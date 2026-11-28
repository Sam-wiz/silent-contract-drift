"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Only for type checkers: models.py imports this module, so a runtime import would cycle.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer cent amount as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-" before the dollar sign.
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (end - start); negative if end is earlier."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer (e.g. "1000").
    due must be an ISO date string (YYYY-MM-DD).
    """
    # Imported here: models.py imports this module, so a top-level import would cycle.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an int or integer string")
    if isinstance(balance, str):
        balance = int(balance.strip())
    elif not isinstance(balance, int):
        raise TypeError("balance_cents must be an int or integer string")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
