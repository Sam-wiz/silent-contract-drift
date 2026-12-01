"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5  # late only when MORE than 5 days past due
FEE_NUMERATOR = 2  # 2% == 2 / 100, kept as integers (money is never float)
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS whole days past
    its due date. Day GRACE_DAYS itself is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents.

    - Zero or negative balance: no fee.
    - Up to and including 5 days past due: no fee.
    - Otherwise 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division for a positive numerator: ceil(a / b) == -((-a) // b)
    fee = -((-balance_cents * FEE_NUMERATOR) // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in cents.

    That is the outstanding balance plus the one-time late fee, if the invoice
    is late on as_of. Days past due = (as_of - due) in whole days.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
