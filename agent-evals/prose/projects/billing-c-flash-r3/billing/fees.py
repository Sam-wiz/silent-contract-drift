"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice

GRACE_PERIOD_DAYS = 5
LATE_FEE_CAP_CENTS = 4000  # $40.00


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """True iff the invoice is more than 5 days past due on as_of."""
    return days_between(invoice.due, as_of) > GRACE_PERIOD_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_PERIOD_DAYS:
        return 0
    # 2% of balance, rounded up to the cent: ceil(balance / 50)
    fee = (balance_cents + 49) // 50
    return min(fee, LATE_FEE_CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of as_of, in cents."""
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
