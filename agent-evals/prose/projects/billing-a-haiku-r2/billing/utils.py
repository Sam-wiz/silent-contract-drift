"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: billing.models imports this module, so a runtime import would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56", -5 -> "-$0.05"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-8601 date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


_CENTS_RE = re.compile(r"[+-]?\d+")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of whole cents (e.g. "12345").
    due must be a YYYY-MM-DD string. Raises ValueError on malformed input.
    """
    # Imported here: billing.models imports this module, so a top-level import would be circular.
    from .models import Invoice

    raw = row["balance_cents"]
    if isinstance(raw, bool):
        raise ValueError(f"balance_cents must be int or str, got bool: {raw!r}")
    if isinstance(raw, int):
        balance_cents = raw
    elif isinstance(raw, str) and _CENTS_RE.fullmatch(raw.strip()):
        balance_cents = int(raw.strip())
    else:
        raise ValueError(f"balance_cents must be whole cents, got {raw!r}")

    due_text = row["due"]
    if not (isinstance(due_text, str) and _DATE_RE.fullmatch(due_text)):
        raise ValueError(f"due must be YYYY-MM-DD, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(due_text),
    )
