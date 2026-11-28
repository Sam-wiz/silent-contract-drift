"""Formatting and date helpers."""
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    # Type-only import: models.py imports this module, so a runtime import
    # at module level would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-", e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from ``start`` to ``end``.

    Negative if ``end`` is before ``start``.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO ``YYYY-MM-DD`` string into a date.

    Raises ValueError if the string is not a valid ISO date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a mapping with keys id, customer, balance_cents
    and due.

    ``balance_cents`` may be an int or an integer string, in cents. Decimal
    strings such as "10.00" raise ValueError, and other non-int types raise
    TypeError. ``due`` must be an ISO ``YYYY-MM-DD`` string.
    """
    from .models import Invoice  # runtime import, deferred to avoid a cycle

    balance = row["balance_cents"]
    if isinstance(balance, str):
        balance = int(balance)  # rejects decimals like "10.00" by design
    elif not isinstance(balance, int) or isinstance(balance, bool):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
