"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
RATE_PERMILLE = 15  # 1.5% expressed as 15 / 1000, keeping the math in integers
CAP_CENTS = 2500  # $25.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is more than 10 days past its due date on as_of.

    On day 10 the invoice is still on time.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in cents: outstanding balance plus any late fee."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents for an invoice.

    An invoice is late only when it is more than 10 days past due. The fee is
    1.5% of the balance, rounded up to the whole cent, and capped at $25.00.
    A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 1.5% (in cents) without floats.
    fee = -(-balance_cents * RATE_PERMILLE // 1000)
    return min(fee, CAP_CENTS)
