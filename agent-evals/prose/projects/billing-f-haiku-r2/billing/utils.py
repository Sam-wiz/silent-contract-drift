"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    For example, 123456 becomes "$1,234.56" and -5 becomes "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or an integer string (e.g. "1050"); decimal
    strings like "10.50" are rejected so money never passes through floats.
    due is an ISO date string (YYYY-MM-DD).
    """
    # Imported here: models.py imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    balance_cents = balance if isinstance(balance, int) else int(balance)
    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance_cents,
        due=parse_date(row["due"]),
    )
