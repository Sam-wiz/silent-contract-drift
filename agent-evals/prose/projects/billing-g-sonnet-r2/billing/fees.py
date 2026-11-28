"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 1  # 2% == 1/50
FEE_DENOMINATOR = 50
CAP_CENTS = 4000


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is late on `as_of`: strictly more than the grace
    period past its due date (day 5 is still on time). Depends on dates only;
    whether a fee is owed also depends on the balance (see `late_fee`)."""
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Amount due in integer cents on `as_of`: the outstanding balance plus
    any late fee owed that day. The fee is one-time and is computed from the
    outstanding balance, so a zero or negative balance is returned unchanged."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Late fee in integer cents per docs/SPEC.md, 'Late fees'."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # 2% of the balance, rounded up to the whole cent (integer ceiling).
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, CAP_CENTS)
