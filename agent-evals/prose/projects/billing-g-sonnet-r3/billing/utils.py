"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as dollars, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date. Raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with id, customer, balance_cents, due.

    balance_cents may be an int or a string of digits; due is YYYY-MM-DD.
    Raises TypeError for a float/bool balance, ValueError for a malformed
    balance or date, and KeyError for a missing key.
    """
    # Imported here because billing.models imports this module (for fmt).
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool) or not isinstance(balance, (int, str)):
        raise TypeError("balance_cents must be an int or a string of digits")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(balance),  # int("12.5") raises: money is integer cents
        due=parse_date(row["due"]),
    )
