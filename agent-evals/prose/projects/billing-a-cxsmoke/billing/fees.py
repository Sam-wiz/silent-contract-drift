"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""

from datetime import date

from .models import Invoice


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 10:
        return 0

    # 1.5% is 3/200. Ceiling division rounds the fee up to a whole cent.
    fee_cents = (balance_cents * 3 + 199) // 200
    return min(fee_cents, 2500)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether an invoice is more than 10 days past due on a date."""
    return (as_of - invoice.due).days > 10


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the outstanding balance plus any late fee owed on a date."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
