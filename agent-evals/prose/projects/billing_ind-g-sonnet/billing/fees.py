"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_RATE_PER_MILLE = 20  # 2%
FEE_CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round up to the whole cent, no floats.
    fee = -(-balance_cents * FEE_RATE_PER_MILLE // 1000)
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff ``late_fee`` charges a non-zero fee for the invoice on ``as_of``."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Invoice balance plus the late fee for its days past due on ``as_of``, in cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
