"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
FEE_RATE_PER_MILLE = 15  # 1.5%
FEE_CAP_CENTS = 2500  # $25.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integer math (no floats).
    fee = -(-balance_cents * FEE_RATE_PER_MILLE // 1000)
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    Per the spec, an invoice is late only when it is more than 10 days past
    its due date; on day 10 it is still on time. Lateness depends only on
    the dates, not on the balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus any late fee owed as of that date.
    The late fee is one-time, so it is added once, not per day.
    """
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
