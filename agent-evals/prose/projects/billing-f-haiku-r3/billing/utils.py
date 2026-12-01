"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports this module, so a runtime import
    # at module level would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (end - start).

    The result is negative if end is before start.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents (e.g. "123456").
    due is an ISO date string (YYYY-MM-DD). Money is never parsed as a float.

    Raises KeyError if a key is missing, TypeError if balance_cents is not an
    int or str, and ValueError if a string balance or the due date is malformed.
    """
    # Imported here to avoid a circular import: models.py imports this module.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool) or not isinstance(balance, (int, str)):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    if isinstance(balance, str):
        balance = int(balance.strip())  # raises ValueError on "10.00" or "1e3"

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
