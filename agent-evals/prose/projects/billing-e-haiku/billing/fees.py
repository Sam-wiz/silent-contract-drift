"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from typing import TYPE_CHECKING
from datetime import date

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_NUMERATOR = 2  # 2% == 2/100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past due on as_of.

    Days past due = (as_of - due) in whole days. This depends only on dates;
    the balance does not affect lateness (a zero balance simply incurs no fee).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - A zero or negative balance never incurs a fee.
    - An invoice is late only when more than GRACE_DAYS past due.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0:
        return 0
    if days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2 / 100 using integers only.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus any late fee owed on that date.
    A negative balance (a credit) is passed through unchanged, since no fee
    applies to it.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
