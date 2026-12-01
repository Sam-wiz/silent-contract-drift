"""Formatting and date helpers."""
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    # Type-checking only: billing.models imports fmt from this module at runtime.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-", e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents (e.g. "123456").
    Money is never parsed as a float. due must be an ISO date string (YYYY-MM-DD).
    """
    # Imported here: billing.models imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance)  # rejects "1234.56" and other non-integer text
    elif not isinstance(balance, int) or isinstance(balance, bool):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
