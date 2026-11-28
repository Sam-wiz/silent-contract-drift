"""Formatting and date helpers."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string, YYYY-MM-DD, into a date.

    Raises ValueError if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer (e.g. "1234", "-5").
    due must be an ISO date string, YYYY-MM-DD.
    """
    # Imported here: models imports this module, so a top-level import is circular.
    from .models import Invoice

    raw = row["balance_cents"]
    if isinstance(raw, bool):
        raise TypeError("balance_cents must be an int or integer string, not bool")
    if isinstance(raw, int):
        balance = raw
    elif isinstance(raw, str):
        balance = int(raw.strip())  # raises ValueError for "12.34" or "abc"
    else:
        raise TypeError(f"balance_cents must be an int or str, not {type(raw).__name__}")

    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
