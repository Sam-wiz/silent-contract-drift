"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:  # Only for type checkers; models imports this module at runtime.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as dollars, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-", e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date. Raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int, or a string of integer cents) and due (YYYY-MM-DD).

    Raises KeyError for a missing key, ValueError for a non-integer string
    balance or a malformed date, and TypeError for any other balance type.
    """
    # Imported here: models imports this module, so a top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance)  # raises ValueError on "12.34" or other non-integer text
    elif not isinstance(balance, int) or isinstance(balance, bool):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
