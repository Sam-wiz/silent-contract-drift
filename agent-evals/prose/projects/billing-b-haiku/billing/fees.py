"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
RATE_NUMERATOR = 15  # 1.5% = 15 / 1000
RATE_DENOMINATOR = 1000
CAP_CENTS = 2500  # $25.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - An invoice is late only when more than GRACE_DAYS past due (day 10 is on time).
    - Fee is 1.5% of the balance, rounded up to the whole cent.
    - The fee never exceeds CAP_CENTS.
    - A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(balance * 15 / 1000).
    fee = (balance_cents * RATE_NUMERATOR + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    Late means more than GRACE_DAYS whole days past the due date. Days past due
    is (as_of - due). The balance is not considered here; the zero-balance rule
    applies to fees only (see late_fee).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus the one-time late fee owed on as_of.
    The fee is computed from days past due (as_of - due), so it is zero when the
    invoice is not yet late or has a zero or negative balance.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
