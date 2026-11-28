"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .utils import days_between

GRACE_DAYS = 5          # an invoice is late only when more than 5 days past due
RATE_NUMERATOR = 2      # 2% == 2/100
RATE_DENOMINATOR = 100
CAP_CENTS = 4000        # $40.00


def is_late(invoice, as_of: date) -> bool:
    """Return True if ``invoice`` is late on date ``as_of``.

    An invoice is late only when it is more than GRACE_DAYS whole days past
    its due date. On day GRACE_DAYS it is still on time. The balance does not
    affect lateness; see late_fee for the zero/negative-balance rule.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balance: no fee.
    - Invoice is late only when more than GRACE_DAYS (5) days past due.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0:
        return 0
    if days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    fee = (balance_cents * RATE_NUMERATOR + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return min(fee, CAP_CENTS)


def statement_total(invoice, as_of: date) -> int:
    """Return what the customer owes on ``as_of`` in integer cents.

    This is the outstanding balance plus any late fee owed on that date. Days
    past due are whole days from the due date to ``as_of``. A zero or negative
    balance incurs no fee, so the total equals the balance in that case.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
