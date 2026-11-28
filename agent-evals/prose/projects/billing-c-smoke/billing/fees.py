"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
# 2% expressed as an integer fraction: fee = ceil(balance * 1 / 50).
RATE_NUM = 1
RATE_DEN = 50
CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due
    date; on day GRACE_DAYS it is still on time. This depends only on dates:
    the balance does not affect lateness, only whether a fee is charged.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Late only when more than GRACE_DAYS past due (day 5 is still on time).
    - Fee is 2% of the balance, rounded up to the whole cent.
    - Capped at $40.00.
    - Zero or negative balances never incur a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division on integers: ceil(x / d) == -((-x) // d).
    fee = -((-balance_cents * RATE_NUM) // RATE_DEN)
    return min(fee, CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus the late fee, if one is owed. A fee
    is owed only when the invoice is late on as_of (see is_late). Credits
    (negative balances) are returned as-is, with no fee added.
    """
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) if is_late(invoice, as_of) else 0
    return invoice.balance_cents + fee
