"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_PERCENT = 2  # 2%
CAP_CENTS = 4000  # $40.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round up to the whole cent, no floats.
    fee = -(-balance_cents * FEE_PERCENT // 100)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is late on `as_of`: more than GRACE_DAYS past due.

    Day GRACE_DAYS itself is still on time. Depends only on dates, not on
    the balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed on `as_of`, in cents.

    The fee is the one-time late fee from `late_fee`, so a zero or negative
    balance owes no fee and the total is just the balance.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
