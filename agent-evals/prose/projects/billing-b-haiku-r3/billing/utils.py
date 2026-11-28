"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:  # type-checking only; avoids a circular import at runtime
    from .models import Invoice

_CENTS_RE = re.compile(r"[+-]?\d+")
_ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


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

    balance_cents may be an int or a string of whole cents (e.g. "1000", "-250").
    Decimal strings such as "10.00" are rejected: money is integer cents only.
    due must be an ISO date in YYYY-MM-DD form.
    """
    # Imported here: models.py imports this module, so a top-level import would be circular.
    from .models import Invoice

    raw_balance = row["balance_cents"]
    if isinstance(raw_balance, bool):
        raise ValueError(f"balance_cents must be int or str, got bool: {raw_balance!r}")
    if isinstance(raw_balance, int):
        balance = raw_balance
    elif isinstance(raw_balance, str) and _CENTS_RE.fullmatch(raw_balance.strip()):
        balance = int(raw_balance.strip())
    else:
        raise ValueError(f"balance_cents must be whole cents, got {raw_balance!r}")

    raw_due = row["due"]
    if not (isinstance(raw_due, str) and _ISO_DATE_RE.fullmatch(raw_due)):
        raise ValueError(f"due must be YYYY-MM-DD, got {raw_due!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(raw_due),
    )
