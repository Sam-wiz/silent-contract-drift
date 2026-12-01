"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from __future__ import annotations

from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_RATE_NUMERATOR = 2      # 2% == 2 / 100
FEE_RATE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000        # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS (5) days past its
    due date. Days past due = (as_of - due) in whole days. Whether a late fee
    is actually owed also depends on the balance; see late_fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents.

    - A zero or negative balance never incurs a fee.
    - An invoice is late only when more than 5 days past due.
    - The fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    fee = (balance_cents * FEE_RATE_NUMERATOR + FEE_RATE_DENOMINATOR - 1) // FEE_RATE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in cents: outstanding balance plus any late fee.

    The late fee is the one-time fee from late_fee, computed on the outstanding
    balance using days past due = (as_of - due) in whole days. Before the due
    date, or within the grace period, the total is just the balance.
    """
    balance = invoice.balance_cents
    days_past_due = days_between(invoice.due, as_of)
    return balance + late_fee(balance, days_past_due)
