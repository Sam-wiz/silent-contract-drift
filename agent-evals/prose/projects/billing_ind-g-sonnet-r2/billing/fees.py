"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_PERMILLE = 20  # 2% expressed in thousandths, to stay in integers
CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integer arithmetic: round up to the whole cent.
    fee = -(-balance_cents * FEE_PERMILLE // 1000)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff late_fee would charge a non-zero fee for this invoice on as_of."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Invoice balance plus the late fee owed on as_of, in integer cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
