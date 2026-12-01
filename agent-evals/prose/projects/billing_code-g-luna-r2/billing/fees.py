"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS

if TYPE_CHECKING:
    from .models import Invoice


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is past the terms' grace period on as_of."""
    return (as_of - invoice.due).days > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the invoice balance plus any late fee owed as of the given date."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0

    # Integer ceiling division keeps all money in cents and rounds any
    # fractional cent upward.
    fee_cents = (balance_cents * FEE_RATE_NUM + FEE_RATE_DEN - 1) // FEE_RATE_DEN
    return min(fee_cents, CAP_CENTS)
