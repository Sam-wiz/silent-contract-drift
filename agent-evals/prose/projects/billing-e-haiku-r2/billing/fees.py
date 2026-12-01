"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # an invoice is late only when more than 5 days past due
FEE_BASIS_POINTS = 200   # 2%, expressed as 200 / 10_000
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past its due date on as_of.

    Days past due = (as_of - due) in whole days. On day 5 the invoice is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee while days_past_due <= 5 (grace period).
    - A zero or negative balance never incurs a fee.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integer arithmetic: no floats.
    fee = -(-balance_cents * FEE_BASIS_POINTS // 10_000)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on as_of. The late fee
    is computed from days past due = (as_of - due) in whole days, so an invoice
    not yet due, or still within the grace period, has total equal to its balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
