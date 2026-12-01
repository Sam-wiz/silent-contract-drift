"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models imports fmt from this module at runtime.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. -5 -> "-$0.05"."""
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
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer number of cents.
    due is an ISO date string (YYYY-MM-DD).
    """
    # Imported here: models imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance.strip(), 10)  # rejects "10.50": money is integer cents
    elif isinstance(balance, bool) or not isinstance(balance, int):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
