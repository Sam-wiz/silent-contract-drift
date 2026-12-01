"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-checking only: models.py imports this module, so importing Invoice
    # at runtime here would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    Example: 123456 -> "$1,234.56"; -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end (end - start).

    Negative if end is before start.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer number of cents.
    due is an ISO date string (YYYY-MM-DD).
    """
    # Local import: models.py imports this module, so a top-level import here
    # would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an int or integer string, not bool")
    if isinstance(balance, int):
        balance_cents = balance
    elif isinstance(balance, str):
        # int() rejects "12.34" and "1e3", so money is never parsed as a float.
        balance_cents = int(balance.strip())
    else:
        raise TypeError(f"balance_cents must be an int or string, not {type(balance).__name__}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(row["due"]),
    )
