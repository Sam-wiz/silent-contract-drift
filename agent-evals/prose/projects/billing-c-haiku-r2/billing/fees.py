"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_RATE_BPS = 200  # 2% expressed in basis points (1/10000)
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past due on as_of.

    Days past due = (as_of - due) in whole days. On the grace day itself the
    invoice is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balances incur no fee.
    - An invoice is late only when more than GRACE_DAYS past due.
    - The fee is 2% of the balance, rounded up to the whole cent,
      and capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    fee = (balance_cents * FEE_RATE_BPS + 9999) // 10000
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on that date.
    The late fee is computed from the days past due on as_of, so it is zero
    within the grace period and for non-positive balances.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
