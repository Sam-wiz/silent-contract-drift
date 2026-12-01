"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2        # 2% = 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is more than GRACE_DAYS past its due date on as_of.

    Day 5 past due is still on time. This considers only the due date, not the
    balance; a zero-balance invoice can be late but never incurs a fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee while days_past_due <= 5 (on day 5 the invoice is still on time).
    - No fee on a zero or negative balance.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integer math: ceil(balance * 0.02) without floats.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee. Days past due are
    (as_of - due) in whole days, and late_fee applies the grace period, so an
    invoice that is not yet late, or is on day 5, adds nothing.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
