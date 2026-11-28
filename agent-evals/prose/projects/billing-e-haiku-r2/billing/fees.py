"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between


GRACE_DAYS = 5          # an invoice is late only when MORE than 5 days past due
FEE_NUMERATOR = 2       # 2% == 2 / 100, kept integer to avoid floats
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000    # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff invoice is late on as_of, per docs/SPEC.md.

    Late means more than GRACE_DAYS whole days past the due date. Day 5 is
    still on time. An invoice not yet due (or not yet past due) is not late.
    This follows the spec's definition of lateness, which depends only on
    days; whether a late invoice owes a fee is decided by late_fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents, per docs/SPEC.md.

    An invoice is late only when more than GRACE_DAYS past due. The fee is
    2% of the balance, rounded up to the whole cent, capped at $40.00.
    Zero or negative balances never incur a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 2 / 100) using integer arithmetic only.
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus the one-time late fee, if any, per
    docs/SPEC.md. Days past due = (as_of - due) in whole days, and the fee is
    computed by late_fee on the outstanding balance. A zero or negative balance
    incurs no fee, so its total is the balance itself.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
