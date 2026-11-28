"""Formatting and date helpers."""
import re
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
    """Return the whole number of days from start to end (end - start)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_CENTS_RE = re.compile(r"-?[0-9]+")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of whole cents (e.g. "-500").
    Decimal strings such as "12.34" are rejected: money is integer cents.
    due must be YYYY-MM-DD.

    Raises ValueError for a malformed balance_cents or due value, and
    KeyError if a required key is missing.
    """
    # Imported here: models.py imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise ValueError(f"balance_cents must be int or string, got {balance!r}")
    if isinstance(balance, str):
        text = balance.strip()
        if not _CENTS_RE.fullmatch(text):
            raise ValueError(f"balance_cents must be whole cents, got {balance!r}")
        balance = int(text)
    elif not isinstance(balance, int):
        raise ValueError(f"balance_cents must be int or string, got {balance!r}")

    due_text = row["due"]
    if not isinstance(due_text, str) or not _DATE_RE.fullmatch(due_text):
        raise ValueError(f"due must be YYYY-MM-DD, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(due_text),
    )
