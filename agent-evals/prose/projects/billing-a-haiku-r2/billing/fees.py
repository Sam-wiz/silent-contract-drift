"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


GRACE_DAYS = 10
FEE_NUMERATOR = 3      # 1.5% == 3 / 200
FEE_DENOMINATOR = 200
FEE_CAP_CENTS = 2500   # $25.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past its due date on as_of.

    Days past due = as_of - due, in whole days. Being exactly GRACE_DAYS past due
    is still on time. The balance does not affect lateness; only the fee depends on it.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of in integer cents: outstanding balance plus any late fee.

    Days past due = as_of - due, in whole days. A zero or negative balance gets no fee,
    so its total is just the balance.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee on a zero or negative balance.
    - No fee unless the invoice is more than GRACE_DAYS past due.
    - Fee is 1.5% of the balance, rounded up to the whole cent (integer math only).
    - Fee never exceeds FEE_CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # ceil(balance * 1.5%) computed as integer arithmetic: ceil(x / d) == (x + d - 1) // d
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)
