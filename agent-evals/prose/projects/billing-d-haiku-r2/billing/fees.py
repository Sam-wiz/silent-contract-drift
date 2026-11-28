"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5           # late only when more than 5 days past due (v1.3)
FEE_RATE_PER_MILLE = 20  # 2%, expressed as 20 per 1000 to stay in integers (v1.3)
FEE_CAP_CENTS = 4000     # $40.00 (v1.3)


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than 5 days past its due date
    (days past due = as_of - due, in whole days). Day 5 is still on time.
    Lateness is date-based only; the zero-balance rule governs fees, not lateness.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee within the 5-day grace period (day 5 is still on time).
    - 2% of the outstanding balance, rounded up to the whole cent.
    - Capped at $40.00.
    - Zero or negative balances never incur a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division for a positive numerator: ceil(x / d) == -(-x // d).
    fee = -(-balance_cents * FEE_RATE_PER_MILLE // 1000)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on that date.
    A negative balance is returned as-is, since no fee applies to it.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
