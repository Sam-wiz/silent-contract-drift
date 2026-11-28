"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    # Type-only import: models.py imports fmt from this module, so importing
    # Invoice at runtime here would be circular.
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string.

    Example: 123456 -> "$1,234.56"; -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the number of whole days from ``start`` to ``end``.

    Negative if ``end`` is before ``start``.
    """
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO 8601 date string into a ``date``.

    Raises ValueError if the text is not a valid date.
    """
    return date.fromisoformat(text)


_CENTS_RE = re.compile(r"-?\d+")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of whole cents (e.g. "1000").
    due must be a YYYY-MM-DD string. Raises ValueError on malformed input.
    """
    # Imported here: models.py imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice

    raw_balance = row["balance_cents"]
    if isinstance(raw_balance, bool):
        raise ValueError(f"balance_cents must be int or string, got bool: {raw_balance!r}")
    if isinstance(raw_balance, int):
        balance_cents = raw_balance
    elif isinstance(raw_balance, str) and _CENTS_RE.fullmatch(raw_balance.strip()):
        balance_cents = int(raw_balance.strip())
    else:
        raise ValueError(f"balance_cents must be whole cents, got {raw_balance!r}")

    raw_due = row["due"]
    if not (isinstance(raw_due, str) and _DATE_RE.fullmatch(raw_due)):
        raise ValueError(f"due must be YYYY-MM-DD, got {raw_due!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance_cents,
        due=parse_date(raw_due),
    )
