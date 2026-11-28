"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """True iff `invoice` is more than 10 days past due on `as_of`."""
    return days_between(invoice.due, as_of) > 10


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 10:
        return 0
    # 1.5% of balance in cents = balance_cents * 15 / 1000, rounded up.
    return min(-(-(balance_cents * 15) // 1000), 2500)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Outstanding balance plus any late fee owed on `as_of`, in cents."""
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
