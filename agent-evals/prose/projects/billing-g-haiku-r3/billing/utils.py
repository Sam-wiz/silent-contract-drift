"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports this module, so a runtime import
    # at module level would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts are prefixed with "-", e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int or integer string, in cents) and due (YYYY-MM-DD).

    Raises TypeError if balance_cents is not an int or str (bool is rejected),
    and ValueError if a string balance is not a whole-number integer.
    """
    # Imported here: models.py imports this module, so a top-level import
    # would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool) or not isinstance(balance, (int, str)):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    # int() rejects decimals such as "12.34", so money stays in whole cents.
    balance_cents = int(balance)
    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance_cents,
        due=parse_date(row["due"]),
    )
