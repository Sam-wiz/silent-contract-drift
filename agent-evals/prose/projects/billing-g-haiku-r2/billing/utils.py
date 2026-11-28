"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports fmt from this module, so a runtime
    # import here would be circular.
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
    """Return the whole number of days from ``start`` to ``end`` (end - start).

    The result is negative when ``end`` is before ``start``.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a ``date``.

    Raises ValueError if the string is not a valid date.
    """
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string holding an integer (e.g. "1234").
    due must be a YYYY-MM-DD string. Raises ValueError on malformed values and
    KeyError if a required key is missing.
    """
    # Runtime import (not top-level) to avoid a circular import with models.py.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise ValueError(f"balance_cents must be an integer, got {balance!r}")
    if isinstance(balance, int):
        balance_cents = balance
    elif isinstance(balance, str):
        balance_cents = int(balance.strip())  # rejects "12.34" and other non-integers
    else:
        raise ValueError(f"balance_cents must be an integer or string, got {balance!r}")

    due_text = row["due"]
    if not isinstance(due_text, str) or not _ISO_DATE.fullmatch(due_text):
        raise ValueError(f"due must be a YYYY-MM-DD string, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(due_text),
    )
