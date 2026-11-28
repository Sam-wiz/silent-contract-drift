"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports this module at runtime, so a
    # runtime import here would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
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

    balance_cents may be an int or a string of an integer (e.g. "12345").
    Floats are rejected, since money is integer cents. due is YYYY-MM-DD.

    Raises TypeError if balance_cents is neither int nor str (bool included),
    ValueError if a string balance_cents is not an integer, and KeyError if a
    required key is missing.
    """
    # Imported here: models.py imports this module, so a top-level import
    # would be circular.
    from .models import Invoice

    raw = row["balance_cents"]
    if isinstance(raw, bool) or not isinstance(raw, (int, str)):
        raise TypeError(f"balance_cents must be int or str, got {type(raw).__name__}")
    if isinstance(raw, str):
        raw = raw.strip()
        if not raw.lstrip("+-").isdigit():
            raise ValueError(f"balance_cents is not an integer string: {row['balance_cents']!r}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(raw),
        due=parse_date(row["due"]),
    )
