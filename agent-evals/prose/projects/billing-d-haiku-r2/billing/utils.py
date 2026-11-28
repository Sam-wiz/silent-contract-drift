"""Formatting and date helpers."""
import re
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from .models import Invoice

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def fmt(cents: int) -> str:
    """Format integer cents as a dollar string, e.g. 123456 -> "$1,234.56".

    Negative amounts get a leading "-" before the dollar sign.
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the whole number of days from start to end (negative if end is earlier)."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string (YYYY-MM-DD) into a date."""
    return date.fromisoformat(text)


def parse_invoice(row: Mapping[str, Any]) -> "Invoice":
    """Build an Invoice from a dict with keys id, customer, balance_cents, due.

    balance_cents may be an int or a string of an integer number of cents
    (e.g. "123456"); decimal strings such as "1234.56" are rejected, since
    money is integer cents. due must be a YYYY-MM-DD string.
    """
    from .models import Invoice  # local import: models imports this module

    balance = row["balance_cents"]
    if isinstance(balance, bool):
        raise ValueError(f"balance_cents must be an int or integer string, got {balance!r}")
    if isinstance(balance, str):
        if not re.fullmatch(r"[+-]?\d+", balance.strip()):
            raise ValueError(f"balance_cents must be an integer number of cents, got {balance!r}")
        balance = int(balance)
    elif not isinstance(balance, int):
        raise ValueError(f"balance_cents must be an int or integer string, got {balance!r}")

    due_text = row["due"]
    if not isinstance(due_text, str) or not _ISO_DATE.fullmatch(due_text):
        raise ValueError(f"due must be a YYYY-MM-DD string, got {due_text!r}")

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=balance,
        due=parse_date(due_text),
    )
