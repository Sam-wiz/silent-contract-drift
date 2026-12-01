"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2       # 2% = 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000    # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past due on as_of."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any.
    Days past due = as_of - due, in whole days.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balances never incur a fee.
    - An invoice is late only when more than GRACE_DAYS past due.
    - Fee is 2% of the balance, rounded up to the whole cent (integer math).
    - The fee is capped at FEE_CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 0.02) in cents, using integer arithmetic only.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)
