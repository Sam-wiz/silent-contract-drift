"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models imports this module, so a runtime import would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_cents(value: int | str) -> int:
    """Return an integer cent amount from an int or a plain integer string.

    Floats and decimal strings such as "10.00" are rejected: money is integer cents.
    """
    if isinstance(value, bool):
        raise ValueError(f"balance_cents must be an integer, got {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return int(text)
    raise ValueError(f"balance_cents must be an integer, got {value!r}")
    """Return an integer cent amount from an int or a plain integer string.

    Floats and decimal strings such as "10.00" are rejected: money is integer cents.
    """
    if isinstance(value, bool):
        raise ValueError(f"balance_cents must be an integer, got {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return int(text)
    raise ValueError(f"balance_cents must be an integer, got {value!r}")


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or an integer string; due is YYYY-MM-DD.
    """
    # Imported here: models imports this module, so a top-level import would be circular.
    from .models import Invoice

    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=parse_cents(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
