"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
LATE_FEE_RATE_NUM = 20  # 2% = 20/1000 of the balance
LATE_FEE_CAP_CENTS = 4000


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is more than GRACE_DAYS past its due date on as_of."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = (balance_cents * LATE_FEE_RATE_NUM + 999) // 1000
    return min(fee, LATE_FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed on as_of, in cents."""
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
