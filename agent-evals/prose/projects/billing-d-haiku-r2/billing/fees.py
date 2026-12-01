"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2      # 2% == 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000   # $40.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee while days_past_due <= 5 (grace period; day 5 is still on time).
    - No fee for a zero or negative balance.
    - Otherwise 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% using integers only.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Per docs/SPEC.md, an invoice is late only when it is more than 5 days past
    its due date; on day 5 it is still on time. Days past due are whole days
    from the due date to as_of. Balance does not affect lateness.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any.
    A zero or negative balance never incurs a fee, so the total is the balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
