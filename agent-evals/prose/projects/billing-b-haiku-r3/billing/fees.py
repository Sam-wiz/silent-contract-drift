"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10          # late only when more than 10 days past due
FEE_RATE_NUM = 15        # 1.5% == 15 / 1000, kept in integers
FEE_RATE_DEN = 1000
FEE_CAP_CENTS = 2500     # $25.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Per docs/SPEC.md, an invoice is late only when it is more than 10 days
    past its due date (as_of minus due, in whole days). Day 10 is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on that date.
    The late fee uses whole days from the due date to as_of. A zero or
    negative balance owes no fee, so the total is just the balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balance: no fee.
    - Not more than 10 days past due (grace period): no fee.
    - Otherwise 1.5% of the balance, rounded up to the whole cent, capped at $25.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: -(-x // d) == ceil(x / d) for x >= 0.
    raw = -(-(balance_cents * FEE_RATE_NUM) // FEE_RATE_DEN)
    return min(raw, FEE_CAP_CENTS)
