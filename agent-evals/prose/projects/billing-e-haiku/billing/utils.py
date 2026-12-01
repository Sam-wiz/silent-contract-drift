"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models imports this module for fmt(), so a runtime
    # import here would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    Example: 123456 -> "$1,234.56", -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (end - start)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer (no decimals).
    due must be an ISO date string, YYYY-MM-DD.

    Raises TypeError for a bool or non-int/str balance, and ValueError for a
    balance string that is not an integer or a malformed due date.
    """
    # Imported here: models imports this module for fmt(), so a top-level
    # import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an int or integer string, not bool")
    if isinstance(balance, str):
        balance = int(balance.strip())  # raises ValueError on "12.34" etc.
    elif not isinstance(balance, int):
        raise TypeError(f"balance_cents must be an int or string, got {type(balance).__name__}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
