"""Formatting and date helpers."""
from __future__ import annotations

import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from ``start`` to ``end`` (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string (YYYY-MM-DD) into a ``date``."""
    return date.fromisoformat(text)


def parse_cents(value: int | str) -> int:
    """Return an integer cent amount from an int or a string of digits.

    Floats and other formats are rejected: money is integer cents, never floats.
    """
    if isinstance(value, bool):
        raise TypeError("balance_cents must be an int or string, not bool")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"-?\d+", text):
            return int(text)
        raise ValueError(f"balance_cents must be integer cents, got {value!r}")
    raise TypeError(f"balance_cents must be an int or string, got {type(value).__name__}")


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents; due is YYYY-MM-DD.
    """
    # Imported here: models.py imports this module, so a top-level import would cycle.
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=parse_cents(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
