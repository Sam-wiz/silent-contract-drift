"""Formatting and date helpers."""
import re
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .models import Invoice

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-8601 date string (as accepted by date.fromisoformat) into a date."""
    return date.fromisoformat(text)


def _parse_cents(value: object) -> int:
    """Convert an int or integer string to int cents.

    Raises TypeError for booleans and other types, and ValueError for
    non-integer strings such as "12.50".
    """
    if isinstance(value, bool):
        raise TypeError("balance_cents must be an int or integer string, not bool")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        # int() rejects decimals like "12.50", so money never goes through a float.
        return int(value.strip())
    raise TypeError(f"balance_cents must be an int or string, not {type(value).__name__}")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or an integer string; due must be YYYY-MM-DD.
    Raises KeyError for missing keys, ValueError for a malformed due date,
    and TypeError or ValueError for an invalid balance_cents.
    """
    # Imported here: billing.models imports this module, so a top-level import would be circular.
    from .models import Invoice

    due_text = row["due"]
    if not (isinstance(due_text, str) and _ISO_DATE.fullmatch(due_text)):
        raise ValueError(f"due must be YYYY-MM-DD, got {due_text!r}")
    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=_parse_cents(row["balance_cents"]),
        due=parse_date(due_text),
    )
