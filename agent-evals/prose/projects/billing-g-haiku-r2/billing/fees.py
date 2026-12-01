"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2       # 2% = 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000    # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due
    date. Day GRACE_DAYS is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount the customer owes on as_of, in integer cents.

    This is the outstanding balance plus any late fee owed on that date.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is more than GRACE_DAYS past due. A late
    fee is 2% of the balance, rounded up to the whole cent, capped at
    $40.00. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% using integer arithmetic only.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)
