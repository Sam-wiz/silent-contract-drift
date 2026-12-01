"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3).

All money is integer cents. The 2% fee is computed as balance * 2 / 100
and rounded up to the whole cent with integer arithmetic.
"""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # an invoice is late only when more than 5 days past due
FEE_NUMERATOR = 2        # 2% == 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS (5) days past its
    due date; on day 5 it is still on time. The balance is not considered:
    a zero or negative balance can still be late, but never incurs a fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents for an outstanding balance.

    Returns 0 when the balance is zero or negative, or when the invoice is
    within the 5-day grace period (day 5 is still on time).
    Otherwise returns 2% of the balance rounded up to the cent, capped at
    $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division for non-negative integers: -(-a // b) == ceil(a / b).
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus any late fee owed on that date. The
    late fee is computed from the whole days between the due date and as_of.
    A zero or negative balance is returned unchanged, since it never incurs a
    fee.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
