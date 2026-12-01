"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # invoice is late only when MORE than 5 days past due
FEE_NUMERATOR = 2        # 2% == 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    Late means more than GRACE_DAYS whole days past the due date. The balance
    is not considered here: the spec's lateness rule depends only on dates.
    Use late_fee to decide whether a fee is charged.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balance: no fee.
    - Not more than 5 days past due (grace period): no fee.
    - Otherwise 2% of the balance, rounded up to the whole cent,
      capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(balance * 2 / 100).
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the late fee on that balance, with
    days past due = as_of - due in whole days. Before or at the end of the
    grace period the fee is 0, so the total equals the balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
