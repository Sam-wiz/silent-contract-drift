"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


GRACE_PERIOD_DAYS = 5


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is past its grace period on as_of."""
    return days_between(invoice.due, as_of) > GRACE_PERIOD_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_PERIOD_DAYS:
        return 0

    # Round up 2% (1/50) to a whole cent using integer arithmetic.
    fee_cents = (balance_cents + 49) // 50
    return min(fee_cents, 4_000)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the outstanding balance plus any late fee, in cents."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
