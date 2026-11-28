"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports this module, so a runtime import would be circular.
    from .models import Invoice

_CENTS_RE = re.compile(r"-?\d+")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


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
    """Parse an ISO 8601 date string such as "2026-01-31" into a date.

    Raises ValueError if the string is not a valid date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents is an int or a string of whole cents such as "1000" or "-250";
    decimal strings like "10.00" are rejected. due must be YYYY-MM-DD.

    Raises TypeError for a boolean balance, ValueError for a malformed balance or
    due date, and KeyError if a required key is missing.
    """
    # Imported here: models.py imports this module, so a top-level import would be circular.
    from .models import Invoice

    raw_balance = row["balance_cents"]
    if isinstance(raw_balance, bool):
        raise TypeError("balance_cents must be an int or a string of whole cents")
    if isinstance(raw_balance, int):
        balance_cents = raw_balance
    elif isinstance(raw_balance, str) and _CENTS_RE.fullmatch(raw_balance):
        balance_cents = int(raw_balance)
    else:
        raise ValueError(f"balance_cents must be whole cents, got {raw_balance!r}")

    raw_due = row["due"]
    if not (isinstance(raw_due, str) and _DATE_RE.fullmatch(raw_due)):
        raise ValueError(f"due must be YYYY-MM-DD, got {raw_due!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(raw_due),
    )
