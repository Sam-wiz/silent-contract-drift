"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""

from datetime import date

from .models import Invoice
from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0

    # Integer arithmetic keeps money exact and rounds any fractional cent up.
    fee_cents = (balance_cents * FEE_RATE_NUM + FEE_RATE_DEN - 1) // FEE_RATE_DEN
    return min(fee_cents, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is past the terms' grace period on as_of."""
    return (as_of - invoice.due).days > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the balance plus any late fee owed on the given date, in cents."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
