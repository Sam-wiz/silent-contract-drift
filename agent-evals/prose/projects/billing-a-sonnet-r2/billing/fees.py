"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 2  # 2% == 2/100
FEE_DENOMINATOR = 100
CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Late fee in integer cents per docs/SPEC.md, 'Late fees'."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)  # ceil
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is more than GRACE_DAYS past its due date on as_of."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed on as_of, in integer cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
