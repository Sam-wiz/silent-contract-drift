"""Formatting and date helpers."""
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
    """Whole days from start to end (negative if end is before start)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD); raises ValueError if malformed."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer (cents, never
    floats); due is YYYY-MM-DD. Raises KeyError for a missing key and
    ValueError for a malformed balance or date.
    """
    from .models import Invoice  # models imports this module; avoid a cycle

    raw = row["balance_cents"]
    if isinstance(raw, bool) or not isinstance(raw, (int, str)):
        raise ValueError(f"balance_cents must be an int or integer string: {raw!r}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(raw),
        due=parse_date(row["due"]),
    )
