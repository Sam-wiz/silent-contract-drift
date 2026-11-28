"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-" before the dollar sign, e.g. -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from start to end (end - start); negative if end is earlier."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string (YYYY-MM-DD) into a date. Raises ValueError if invalid."""
    return date.fromisoformat(text)


_CENTS_RE = re.compile(r"-?\d+")
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents is an int or a string of whole cents (e.g. "123456").
    due is an ISO date string in YYYY-MM-DD form. Raises ValueError on bad values.
    """
    from .models import Invoice  # local import: models imports this module

    raw = row["balance_cents"]
    if isinstance(raw, bool):
        raise ValueError(f"balance_cents must be int or string, got bool: {raw!r}")
    if isinstance(raw, int):
        balance_cents = raw
    elif isinstance(raw, str) and _CENTS_RE.fullmatch(raw.strip()):
        balance_cents = int(raw.strip())
    else:
        raise ValueError(f"balance_cents must be whole cents, got {raw!r}")

    raw_due = row["due"]
    if not (isinstance(raw_due, str) and _ISO_DATE_RE.fullmatch(raw_due)):
        raise ValueError(f"due must be YYYY-MM-DD, got {raw_due!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(raw_due),
    )
