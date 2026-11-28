"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2      # 2% == 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000   # $40.00


def is_late(invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS (5) days past
    its due date, so on day 5 it is still on time. Days past due are whole
    days between the due date and as_of. The balance does not affect this.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on as_of. Days
    past due are whole days from the due date to as_of. A zero or negative
    balance incurs no fee, so the total is just the balance in that case.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Grace: an invoice is late only when more than 5 days past due.
    - Fee: 2% of the balance, rounded up to the whole cent.
    - Cap: never more than $40.00.
    - A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)
