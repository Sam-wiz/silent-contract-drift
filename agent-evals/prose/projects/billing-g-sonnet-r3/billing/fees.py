"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_PERMILLE = 20  # 2%
CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integer math: no floats.
    fee = -(-balance_cents * FEE_PERMILLE // 1000)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is more than GRACE_DAYS past its due date on as_of.

    Day GRACE_DAYS itself is still on time. Lateness depends only on the date;
    the balance only affects the fee (see late_fee).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed on as_of, in integer cents.

    A zero or negative balance owes no fee, so the total is the balance as is.
    """
    return invoice.balance_cents + late_fee(
        invoice.balance_cents, days_between(invoice.due, as_of)
    )
