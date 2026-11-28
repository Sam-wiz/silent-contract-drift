"""Formatting and date helpers."""
from __future__ import annotations

import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports this module, so a runtime import
    # at module level would be circular.
    from .models import Invoice

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def fmt(cents: int) -> str:
    """Format an amount in integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign, e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (as accepted by date.fromisoformat) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> Invoice:
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int or integer string, in cents) and due (YYYY-MM-DD).

    Raises ValueError for a boolean or malformed balance or a due date that is
    not YYYY-MM-DD, and TypeError for a balance that is neither int nor str.
    """
    # Runtime import avoids a circular import with models.py.
    from .models import Invoice

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise ValueError(f"balance_cents must be an integer, got {balance!r}")
    if isinstance(balance, str):
        balance = int(balance)  # raises ValueError for "12.34" or "abc"
    elif not isinstance(balance, int):
        raise TypeError(f"balance_cents must be int or str, got {type(balance).__name__}")

    due_text = row["due"]
    if not isinstance(due_text, str) or not _ISO_DATE.fullmatch(due_text):
        raise ValueError(f"due must be YYYY-MM-DD, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(due_text),
    )
