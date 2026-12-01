"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
RATE_PER_MILLE = 20  # 2% expressed as 20 per 1000, to stay in integer math
CAP_CENTS = 4000  # $40.00


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True if the invoice is more than GRACE_DAYS past its due date on as_of."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents.

    An invoice is late only when more than GRACE_DAYS past due. The fee is
    2% of the balance, rounded up to the whole cent, capped at $40.00.
    A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 0.02) using integer arithmetic only
    fee = (balance_cents * RATE_PER_MILLE + 999) // 1000
    return min(fee, CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return what the customer owes on as_of, in cents: outstanding balance plus any late fee."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
