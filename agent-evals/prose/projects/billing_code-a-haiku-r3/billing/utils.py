"""Formatting and date helpers."""
import re
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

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
    """Return the number of whole days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents
    (int or integer string, in cents) and due (YYYY-MM-DD).

    Raises ValueError if due is not in YYYY-MM-DD form.
    """
    # Imported here: models.py imports this module, so a top-level import
    # would be circular.
    from .models import Invoice

    balance = row["balance_cents"]
    balance_cents = int(balance.strip()) if isinstance(balance, str) else int(balance)

    due_text = row["due"]
    if not _ISO_DATE.fullmatch(due_text):
        raise ValueError(f"due must be YYYY-MM-DD, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(due_text),
    )
