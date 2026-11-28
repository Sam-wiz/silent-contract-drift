"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3).

All money is integer cents; no floats are used.
"""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # late only when strictly more than this many days past due
FEE_NUM = 2              # 2% = 2 / 100
FEE_DEN = 100
CAP_CENTS = 4000         # $40.00


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee, in cents, for an invoice.

    - Zero or negative balances never incur a fee.
    - An invoice is late only when more than 5 days past due (day 5 is on time).
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% using integers only.
    fee = -((-balance_cents * FEE_NUM) // FEE_DEN)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of under the current spec.

    Late means more than 5 whole days past the due date; the day-5 mark itself
    is still on time. This is a date rule only: the balance does not affect
    lateness, just the fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in cents: outstanding balance plus any late fee.

    The fee is based on whole days between the due date and as_of. A balance
    that is zero or negative gets no fee, so its total is the balance itself.
    """
    balance = invoice.balance_cents
    return balance + late_fee(balance, days_between(invoice.due, as_of))
