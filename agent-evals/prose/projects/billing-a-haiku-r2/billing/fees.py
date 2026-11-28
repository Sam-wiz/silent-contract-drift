"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice


GRACE_DAYS = 10          # late only when MORE than 10 days past due
FEE_NUMERATOR = 3        # 1.5% == 3 / 200
FEE_DENOMINATOR = 200
FEE_CAP_CENTS = 2500     # $25.00


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """True iff the invoice is more than 10 days past due on as_of.

    Days past due = (as_of - due) in whole days, per docs/SPEC.md. On day 10
    the invoice is still on time. This checks lateness only; a zero or
    negative balance is still "late" here, and late_fee() is what excludes it
    from fees.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Amount owed on as_of in integer cents: outstanding balance plus any late fee.

    The late fee is computed from the days past due on as_of (see late_fee).
    A zero or negative balance owes no fee, so the total is the balance itself.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """One-time late fee in integer cents, per docs/SPEC.md 'Late fees'.

    - No fee while days_past_due <= 10 (grace period).
    - No fee on a zero or negative balance.
    - Fee is 1.5% of the balance, rounded up to the whole cent, capped at $25.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 3 / 200) using integer arithmetic only.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)
