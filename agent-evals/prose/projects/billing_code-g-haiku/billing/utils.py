"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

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
    """Return the number of whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (as accepted by date.fromisoformat) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a mapping with keys id, customer, balance_cents and due.

    balance_cents may be an int or a string of integer cents (e.g. "-250").
    Strings such as "10.00" are rejected because money is integer cents.
    due must be a YYYY-MM-DD string.

    Raises TypeError for a balance that is neither an int nor an integer string
    (including bool), ValueError for a malformed balance string or due date, and
    KeyError when a required key is missing.
    """
    # Imported here: models imports this module, so a top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an integer or integer string, not bool")
    if isinstance(balance, str):
        balance = int(balance)  # rejects "10.00"; money is integer cents
    elif not isinstance(balance, int):
        raise TypeError(
            f"balance_cents must be an integer or integer string, not {type(balance).__name__}"
        )

    due = row["due"]
    if not isinstance(due, str) or not _ISO_DATE.fullmatch(due):
        raise ValueError(f"due must be YYYY-MM-DD, got {due!r}")

    return Invoice(str(row["id"]), str(row["customer"]), balance, parse_date(due))
