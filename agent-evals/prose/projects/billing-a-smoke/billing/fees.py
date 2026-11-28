"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


GRACE_DAYS = 10
FEE_CAP_CENTS = 2500  # $25.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee on a zero or negative balance.
    - No fee unless the invoice is more than GRACE_DAYS past due (day 10 is on time).
    - Fee is 1.5% of the balance, rounded up to the whole cent, capped at $25.00.
    """
    if balance_cents <= 0:
        return 0
    if days_past_due <= GRACE_DAYS:
        return 0
    # 1.5% = 15/1000. Ceiling division in integers avoids floats.
    fee = (balance_cents * 15 + 999) // 1000
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS (10) days past its
    due date, counted in whole days as (as_of - due). Day 10 is still on time.
    Balance does not affect lateness; a zero or negative balance never incurs a
    fee (see late_fee), but this function reports lateness from dates alone.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus the one-time late fee, if any, computed
    from the days past due as of as_of. Balance and fee use the same rules as
    late_fee: a zero or negative balance incurs no fee, so the total is the
    balance itself.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
