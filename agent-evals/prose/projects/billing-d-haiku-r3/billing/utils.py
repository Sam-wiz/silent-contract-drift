"""Formatting and date helpers."""
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:  # type checkers only; avoids a runtime circular import with models.py
    from .models import Invoice


def fmt(cents: int) -> str:
    """Format an integer amount of cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading minus sign: -5 -> "-$0.05".
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of integer cents (e.g. "1000").
    Decimal strings such as "10.00" are rejected: money is integer cents only.
    due must be an ISO date string, YYYY-MM-DD.
    """
    # Imported here: models.py imports fmt from this module, so a top-level
    # import would be circular.
    from .models import Invoice  # noqa: F811  (runtime import; shadows the TYPE_CHECKING one)

    raw = row["balance_cents"]
    if isinstance(raw, bool):
        raise ValueError(f"balance_cents must be an int or integer string, got {raw!r}")
    if isinstance(raw, int):
        balance = raw
    elif isinstance(raw, str):
        try:
            balance = int(raw.strip())
        except ValueError:
            raise ValueError(f"balance_cents must be integer cents, got {raw!r}") from None
    else:
        raise ValueError(f"balance_cents must be an int or integer string, got {raw!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(row["due"]),
    )
