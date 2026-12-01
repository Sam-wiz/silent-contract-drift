"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_DAYS = 10
FEE_RATE_NUM = 15  # 1.5% == 15/1000
FEE_RATE_DEN = 1000
FEE_CAP_CENTS = 2500


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Late fee in integer cents, per docs/SPEC.md 'Late fees'."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: no floats.
    fee = -(-balance_cents * FEE_RATE_NUM // FEE_RATE_DEN)
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff late_fee charges a non-zero fee for this invoice on as_of."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Amount owed in cents on as_of: the balance plus any late fee."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
