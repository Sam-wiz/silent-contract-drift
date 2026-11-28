"""Formatting, date, and invoice parsing helpers."""
from datetime import date
from typing import TYPE_CHECKING, TypedDict, Union

if TYPE_CHECKING:
    from .models import Invoice


class _InvoiceRow(TypedDict):
    id: str
    customer: str
    balance_cents: Union[str, int]
    due: str


def fmt(cents: int) -> str:
    """Format integer cents as a signed dollar amount with two decimal places."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start: date, end: date) -> int:
    """Return the signed number of whole days from start to end."""
    return (end - start).days


def parse_date(text: str) -> date:
    """Parse an ISO-format date string."""
    return date.fromisoformat(text)


def parse_invoice(row: _InvoiceRow) -> "Invoice":
    """Build an invoice from a row with integer or string cents and a date string."""
    # Invoice uses fmt from this module for its string representation.
    from .models import Invoice

    return Invoice(
        id=row["id"],
        customer=row["customer"],
        balance_cents=int(row["balance_cents"]),
        due=parse_date(row["due"]),
    )
