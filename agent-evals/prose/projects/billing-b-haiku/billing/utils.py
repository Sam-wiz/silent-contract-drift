"""Formatting and date helpers."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:  # avoid a runtime cycle: models imports this module
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign, e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-8601 date string such as "2026-01-31" into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with id, customer, balance_cents (str or int)
    and due (YYYY-MM-DD).

    A string balance must be a plain integer number of cents (e.g. "1050");
    decimal strings such as "10.50" raise ValueError. Missing keys raise KeyError.
    """
    from .models import Invoice  # local import: models imports this module

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance.strip())  # rejects "10.50" and other non-integers
    elif not isinstance(balance, int) or isinstance(balance, bool):
        raise TypeError(f"balance_cents must be str or int, got {type(balance).__name__}")
    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
