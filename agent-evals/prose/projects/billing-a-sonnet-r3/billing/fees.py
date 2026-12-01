"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 10
FEE_PERMILLE = 15  # 1.5%
FEE_CAP_CENTS = 2500  # $25.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    Late only when more than 10 days past due; 1.5% of the balance rounded
    up to the whole cent; capped at $25.00; never charged on a balance <= 0.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = (balance_cents * FEE_PERMILLE + 999) // 1000  # integer ceiling
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    Per docs/SPEC.md, an invoice is late only when more than 10 days past its
    due date; on day 10 it is still on time. Lateness depends on the date
    alone, not on the balance (late_fee separately charges nothing on a zero
    or negative balance).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the integer cents owed on as_of: the balance plus any late fee.

    The fee is late_fee on the days past due as of that date, so it is zero
    within the grace period and on a zero or negative balance.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
