"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_RATE_PERCENT = 2  # 2%
FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is late on `as_of`: strictly more than the grace
    period past its due date (day 5 is still on time). Lateness depends on
    the date only; whether a fee is owed is `late_fee`'s concern."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Late fee in integer cents: none within the grace period or for a
    non-positive balance; otherwise 2% rounded up, capped at $40.00."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = -(-balance_cents * FEE_RATE_PERCENT // 100)  # ceiling division
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Total owed on `as_of` in integer cents: the outstanding balance plus
    any late fee owed on that date."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
