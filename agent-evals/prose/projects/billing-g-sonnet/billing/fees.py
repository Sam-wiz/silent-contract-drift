"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_NUMERATOR = 2  # 2% == 2/100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Late fee in integer cents: 2% rounded up, capped at $40.00.

    Late only when more than 5 days past due; no fee on a zero/negative balance.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)  # ceiling division
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is late on ``as_of``: more than 5 days past due.

    Days past due is (as_of - due) in whole days; day 5 is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed on ``as_of``, in cents.

    The fee is based on days past due as of that date (see ``late_fee``).
    """
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
