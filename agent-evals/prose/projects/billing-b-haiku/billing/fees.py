"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_RATE_PERMILLE = 20  # 2% expressed as 20 / 1000, keeping money in integers
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due date;
    on day GRACE_DAYS it is still on time. Days past due = as_of - due, in
    whole days. Lateness depends only on dates, not on the balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee while the invoice is within the grace period
      (on day GRACE_DAYS it is still on time).
    - No fee on a zero or negative balance.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% (= balance * 20 / 1000) without floats.
    fee = -((-balance_cents * FEE_RATE_PERMILLE) // 1000)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any, for
    the days past due on as_of. Days past due = as_of - due, in whole days.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
