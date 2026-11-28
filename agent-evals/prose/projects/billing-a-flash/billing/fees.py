"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice

LATE_FEE_CAP_CENTS = 2500
GRACE_PERIOD_DAYS = 10


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_PERIOD_DAYS:
        return 0
    fee = (balance_cents * 3 + 199) // 200  # 1.5%, rounded up to the cent
    return min(fee, LATE_FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is more than 10 days past its due date on `as_of`."""
    return (as_of - invoice.due).days > GRACE_PERIOD_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of `as_of`, in cents."""
    days = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
