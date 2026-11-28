"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

LATE_FEE_NUM = 3  # 1.5% == 3/200
LATE_FEE_DEN = 200
LATE_FEE_CAP_CENTS = 2500
GRACE_DAYS = 10


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = (LATE_FEE_NUM * balance_cents + LATE_FEE_DEN - 1) // LATE_FEE_DEN
    return min(fee, LATE_FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff `invoice` is late on `as_of`: positive balance and more than
    GRACE_DAYS past its due date."""
    return invoice.balance_cents > 0 and days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of `as_of`."""
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
