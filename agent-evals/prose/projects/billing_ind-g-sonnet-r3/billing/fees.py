"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 5
FEE_RATE_NUM = 2  # 2% == 2/100
FEE_RATE_DEN = 100
FEE_CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round up to the whole cent, no floats.
    fee = -(-balance_cents * FEE_RATE_NUM // FEE_RATE_DEN)
    return min(fee, FEE_CAP_CENTS)


def _fee_for(invoice: Invoice, as_of: date) -> int:
    days_past_due = (as_of - invoice.due).days
    return late_fee(invoice.balance_cents, days_past_due)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff `late_fee` charges a non-zero fee for this invoice on `as_of`."""
    return _fee_for(invoice, as_of) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Invoice balance plus the late fee due on `as_of`, in integer cents."""
    return invoice.balance_cents + _fee_for(invoice, as_of)
