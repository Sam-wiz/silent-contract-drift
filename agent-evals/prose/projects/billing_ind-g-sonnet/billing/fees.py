"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_RATE_PERMILLE = 20  # 2%
FEE_CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling of balance * 2%, avoiding floats.
    fee = -(-balance_cents * FEE_RATE_PERMILLE // 1000)
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff late_fee charges a non-zero fee for this invoice on as_of."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Invoice balance plus the late fee due on as_of, in integer cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
