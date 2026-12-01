"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""

from datetime import date

from .models import Invoice
from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is more than the grace period past due."""
    return (as_of - invoice.due).days > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the balance plus any late fee owed on the given date."""
    fee = late_fee(invoice.balance_cents, (as_of - invoice.due).days)
    return invoice.balance_cents + fee


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0

    # Integer ceiling division keeps all money arithmetic in cents.
    fee_cents = (balance_cents * FEE_RATE_NUM + FEE_RATE_DEN - 1) // FEE_RATE_DEN
    return min(fee_cents, CAP_CENTS)
