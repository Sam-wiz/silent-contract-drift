"""Formatting and date helpers."""
from __future__ import annotations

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
    """Return the whole number of days from ``start`` to ``end``.

    The result is negative when ``end`` is before ``start``.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a ``date``.

    Raises ``ValueError`` if the text is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with id, customer, balance_cents
    (int or integer string) and due (YYYY-MM-DD).

    Raises ``TypeError`` if ``balance_cents`` is a float, ``ValueError`` for
    a non-integer balance string or malformed date, and ``KeyError`` if a
    key is missing.
    """
    from .models import Invoice  # deferred: models imports this module

    balance = row["balance_cents"]
    if isinstance(balance, float):
        raise TypeError("balance_cents must be integer cents, not a float")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(balance),
        due=parse_date(row["due"]),
    )
