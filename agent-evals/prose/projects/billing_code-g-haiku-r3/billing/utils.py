"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models imports fmt from utils, so a runtime import
    # here would be circular.
    from .models import Invoice

_CENTS_RE = re.compile(r"-?\d+")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign before the dollar sign.
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date.

    Raises ValueError if the text is not a valid date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int, or integer string such as "1000" or "-250") and due (YYYY-MM-DD).

    Raises ValueError for a malformed balance or date, and KeyError for a
    missing key.
    """
    # Imported here at runtime to avoid a circular import (see TYPE_CHECKING above).
    from .models import Invoice

    raw_balance = row["balance_cents"]
    if isinstance(raw_balance, bool):
        raise ValueError(f"balance_cents must be an int or integer string, got {raw_balance!r}")
    if isinstance(raw_balance, int):
        balance = raw_balance
    elif isinstance(raw_balance, str) and _CENTS_RE.fullmatch(raw_balance.strip()):
        balance = int(raw_balance.strip())
    else:
        raise ValueError(f"balance_cents must be an int or integer string, got {raw_balance!r}")

    raw_due = row["due"]
    if not (isinstance(raw_due, str) and _DATE_RE.fullmatch(raw_due)):
        raise ValueError(f"due must be a YYYY-MM-DD string, got {raw_due!r}")

    return Invoice(
        id=str(row["id"]),
        customer=str(row["customer"]),
        balance_cents=balance,
        due=parse_date(raw_due),
    )
