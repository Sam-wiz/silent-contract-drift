"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models imports this module, so a runtime import would be circular.
    from .models import Invoice

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_CENTS = re.compile(r"[+-]?\d+")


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
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents (e.g. "-1250").
    Decimal money strings such as "12.50" are rejected: money is integer cents.
    due must be YYYY-MM-DD. Extra keys are ignored. Raises ValueError on
    malformed values and KeyError on missing keys.
    """
    # Imported here to avoid a circular import: models imports this module.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise ValueError(f"balance_cents must be an int or integer string, got {balance!r}")
    if isinstance(balance, str):
        text = balance.strip()
        if not _CENTS.fullmatch(text):
            raise ValueError(f"balance_cents must be integer cents, got {balance!r}")
        balance = int(text)
    elif not isinstance(balance, int):
        raise ValueError(f"balance_cents must be an int or integer string, got {balance!r}")

    due = row["due"]
    if not isinstance(due, str) or not _ISO_DATE.fullmatch(due):
        raise ValueError(f"due must be YYYY-MM-DD, got {due!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(due),
    )
