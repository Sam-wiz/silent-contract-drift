"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .utils import days_between

MAX_LATE_FEE_CENTS = 4000
GRACE_DAYS = 5


def is_late(invoice, as_of: date) -> bool:
    """True iff `invoice` is more than GRACE_DAYS past its due date on `as_of`."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = (balance_cents * 2 + 99) // 100  # 2%, rounded up to the cent
    return min(fee, MAX_LATE_FEE_CENTS)


def statement_total(invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of `as_of`, in cents."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
