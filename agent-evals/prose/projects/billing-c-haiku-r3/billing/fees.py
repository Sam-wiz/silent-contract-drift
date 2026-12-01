"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
RATE_NUM = 2  # 2% == 2 / 100
RATE_DEN = 100
CAP_CENTS = 4000  # $40.00


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    An invoice is late only when it is more than GRACE_DAYS past its due
    date; on day GRACE_DAYS it is still on time. This checks the date rule
    only: a zero or negative balance still counts as late here, and it is the
    fee calculation that excludes such balances.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when more than GRACE_DAYS past due. The fee is
    2% of the outstanding balance, rounded up to the whole cent, capped at
    $40.00. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% without floats.
    fee = (balance_cents * RATE_NUM + RATE_DEN - 1) // RATE_DEN
    return min(fee, CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return the amount owed on as_of, in integer cents.

    This is the outstanding balance plus the one-time late fee (if any) for
    the days past due on as_of. The fee is zero during the grace period and
    for zero or negative balances, so the total is just the balance then.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
