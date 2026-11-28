"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice

_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_CENTS_RE = re.compile(r"[+-]?\d+")


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. -5 -> "-$0.05"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string into a date object."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of whole cents (e.g. "-1234").
    due must be a YYYY-MM-DD string. Raises ValueError or TypeError on bad input.
    """
    # Imported here: billing.models imports this module, so a top-level import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise TypeError("balance_cents must be an int or string, not bool")
    if isinstance(balance, int):
        balance_cents = balance
    elif isinstance(balance, str):
        text = balance.strip()
        if not _CENTS_RE.fullmatch(text):
            raise ValueError(f"balance_cents is not an integer string: {balance!r}")
        balance_cents = int(text)
    else:
        raise TypeError(f"balance_cents must be an int or string, not {type(balance).__name__}")

    due_text = row["due"]
    if not isinstance(due_text, str) or not _ISO_DATE_RE.fullmatch(due_text):
        raise ValueError(f"due must be YYYY-MM-DD: {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(due_text),
    )
