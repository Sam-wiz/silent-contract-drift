"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_RATE_NUM = 2  # 2% expressed as 2/100 to stay in integer math
FEE_RATE_DEN = 100
FEE_CAP_CENTS = 4000  # $40.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents.

    - Zero or negative balances never incur a fee.
    - An invoice is late only when more than GRACE_DAYS past due.
    - The fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    fee = (balance_cents * FEE_RATE_NUM + FEE_RATE_DEN - 1) // FEE_RATE_DEN
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late when more than GRACE_DAYS whole days have passed since its
    due date. Balance is not considered: a zero or negative balance is still late,
    it just never incurs a fee (see late_fee).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in cents: outstanding balance plus any late fee.

    The late fee is computed on the outstanding balance, using the whole days
    between the due date and as_of. A zero or negative balance adds no fee.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
