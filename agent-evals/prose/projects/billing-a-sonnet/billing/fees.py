"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
FEE_NUMERATOR = 15  # 1.5% == 15 / 1000
FEE_DENOMINATOR = 1000
FEE_CAP_CENTS = 2500


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round up to the whole cent, no floats.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is late on as_of.

    Per the spec, an invoice is late only when it is more than 10 days past
    its due date; on day 10 it is still on time. Lateness depends on the date
    alone, not on the balance.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the outstanding balance plus any late fee owed on as_of, in cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
