"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
RATE_NUMERATOR = 3      # 1.5% == 3 / 200
RATE_DENOMINATOR = 200
CAP_CENTS = 2500        # $25.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due date;
    on day GRACE_DAYS it is still on time. Days past due are whole days from
    the due date to as_of.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of, in integer cents: outstanding balance plus any late fee.

    Days past due are whole days from the due date to as_of. A zero or negative
    balance incurs no fee, so the total is the balance itself in that case.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - A zero or negative balance never incurs a fee.
    - An invoice is late only when more than GRACE_DAYS past due.
    - The fee is 1.5% of the balance, rounded up to the whole cent.
    - The fee is capped at CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 3 / 200) using integer arithmetic only.
    fee = (balance_cents * RATE_NUMERATOR + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return min(fee, CAP_CENTS)
