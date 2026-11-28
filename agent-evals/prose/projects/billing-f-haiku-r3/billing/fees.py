"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
RATE_NUMERATOR = 2      # 2% == 2/100
RATE_DENOMINATOR = 100
CAP_CENTS = 4000        # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than 5 days past its due date.
    On day 5 it is still on time. Dates before the due date are never late.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any.
    The late fee is computed from whole days between the due date and as_of.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balance: no fee.
    - Late only when more than 5 days past due (day 5 is still on time).
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% using integers only.
    fee = (balance_cents * RATE_NUMERATOR + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return min(fee, CAP_CENTS)
