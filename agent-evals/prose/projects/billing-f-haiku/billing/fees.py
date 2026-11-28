"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
RATE_NUMERATOR = 2  # 2% == 2 / 100
RATE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS (5) days past its
    due date; on day 5 it is still on time. Lateness does not depend on the
    balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - A zero or negative balance never incurs a fee.
    - An invoice is late only when more than 5 days past due.
    - The fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(balance * 2 / 100).
    fee = -((-balance_cents * RATE_NUMERATOR) // RATE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the late fee for the days past due
    on as_of. A zero or negative balance owes no fee, so its total is the balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
