"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between


GRACE_DAYS = 5          # v1.3: late only when more than 5 days past due
RATE_NUMERATOR = 2      # v1.3: 2% = 2 / 100
RATE_DENOMINATOR = 100
CAP_CENTS = 4000        # v1.3: $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of, per docs/SPEC.md (v1.3).

    An invoice is late only when it is more than GRACE_DAYS (5) days past its
    due date, so day 5 is still on time. The balance is not considered here:
    a zero or negative balance is never charged a fee (see late_fee), but
    lateness is a property of the due date.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents, per docs/SPEC.md (v1.3).

    - An invoice is late only when more than 5 days past due.
    - Fee is 2% of the balance, rounded up to the whole cent.
    - Fee never exceeds $40.00.
    - A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2 / 100 using integers only.
    fee = (balance_cents * RATE_NUMERATOR + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return min(fee, CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus the late fee owed on that date, where
    the late fee is computed from the days past due as of as_of (see late_fee).
    A zero or negative balance gets no fee, so its total is just the balance.
    """
    return invoice.balance_cents + late_fee(
        invoice.balance_cents, days_between(invoice.due, as_of)
    )
