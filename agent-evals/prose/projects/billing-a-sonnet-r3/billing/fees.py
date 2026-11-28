"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from __future__ import annotations

from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_BASIS_POINTS = 200  # 2%
CAP_CENTS = 4000  # $40.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round up to the whole cent, no floats.
    fee = -(-balance_cents * FEE_BASIS_POINTS // 10_000)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff `invoice` is late on `as_of`.

    Late means more than GRACE_DAYS whole days past the due date; on the last
    grace day the invoice is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the integer cents owed on `as_of`: the outstanding balance plus
    any late fee due under the late-fee terms.

    The fee is one-time and based on the outstanding balance, so a zero or
    negative balance is returned unchanged.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
