"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .utils import days_between


GRACE_DAYS = 10
RATE_NUMERATOR = 15       # 1.5% == 15 / 1000
RATE_DENOMINATOR = 1000
CAP_CENTS = 2500          # $25.00


def is_late(invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than 10 whole days past due on as_of.

    Days past due = as_of - due, in whole days. Day 10 is still on time.
    The spec's lateness rule does not depend on the balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents, per docs/SPEC.md.

    - An invoice is late only when more than 10 days past due.
    - Fee is 1.5% of the outstanding balance, rounded up to the whole cent.
    - The fee is capped at $25.00.
    - A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(a / b) == -((-a) // b).
    raw = -((-balance_cents * RATE_NUMERATOR) // RATE_DENOMINATOR)
    return min(raw, CAP_CENTS)


def statement_total(invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any.
    Days past due = as_of - due, in whole days.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
